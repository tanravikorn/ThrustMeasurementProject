#include <Arduino.h>
#include "globalData.h"
#include "esp_timer.h"

#define IR_SENSOR_PIN 13

// === RPM limits ===
#define MAX_RPM 15000
#define MIN_RPM 100

// === Debounce config ===
// At 15000 RPM with 1 pulse/rev: period = 4000us
// Debounce should be ~25% of minimum expected period
#define DEBOUNCE_US 1000

// === Timeout config ===
// Time without pulse to consider motor stopped (500ms)
#define TIMEOUT_US 500000

// === EMA config ===
#define EMA_ALPHA 0.15f

// === Encoder config ===
#define PULSES_PER_REV 1

// Minimum valid interval (at MAX_RPM): 60,000,000 / 15000 = 4000us
#define MIN_INTERVAL_US (60000000UL / MAX_RPM / PULSES_PER_REV)
// Maximum valid interval (at MIN_RPM): 60,000,000 / 100 = 600000us
#define MAX_INTERVAL_US (60000000UL / MIN_RPM / PULSES_PER_REV)

volatile uint32_t pulseInterval = 0;
volatile int64_t lastPulseTime = 0;
volatile uint8_t newPulseFlag = 0;

float emaRpm = 0.0f;

// =====================
//        ISR
// =====================
void IRAM_ATTR isr()
{
    int64_t currentTime = esp_timer_get_time();
    int64_t interval = currentTime - lastPulseTime;

    // Reject noise: interval must be within valid RPM range
    if (interval >= DEBOUNCE_US && interval >= MIN_INTERVAL_US)
    {
        pulseInterval = (uint32_t)interval;
        lastPulseTime = currentTime;
        newPulseFlag = 1;
    }
}

// =====================
//     EMA Filter
// =====================
float applyEMA(float smoothed, float newValue, float alpha)
{
    return alpha * newValue + (1.0f - alpha) * smoothed;
}

// =====================
//      Main Task
// =====================
void IRSensorTask(void *pvParameters)
{
    pinMode(IR_SENSOR_PIN, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(IR_SENSOR_PIN), isr, RISING);

    for (;;)
    {
        uint32_t currentInterval;
        int64_t timeSinceLastPulse;
        uint8_t hasNewPulse;

        noInterrupts();
        currentInterval = pulseInterval;
        timeSinceLastPulse = esp_timer_get_time() - lastPulseTime;
        hasNewPulse = newPulseFlag;
        newPulseFlag = 0;
        interrupts();

        // Motor stopped - no pulse for timeout period
        if (timeSinceLastPulse > TIMEOUT_US)
        {
            emaRpm = 0.0f;
            globalData.rpm = 0;
        }
        // Valid interval check
        else if (currentInterval >= MIN_INTERVAL_US && currentInterval <= MAX_INTERVAL_US)
        {
            float rawRpm = 60000000.0f / ((float)currentInterval * PULSES_PER_REV);

            // Clamp RPM to valid range
            if (rawRpm > MAX_RPM) rawRpm = MAX_RPM;
            if (rawRpm < MIN_RPM) rawRpm = 0.0f;

            // Apply EMA filter
            if (emaRpm < 1.0f)
            {
                // First valid reading - initialize directly
                emaRpm = rawRpm;
            }
            else
            {
                emaRpm = applyEMA(emaRpm, rawRpm, EMA_ALPHA);
            }

            globalData.rpm = (int)emaRpm;
        }

        vTaskDelay(pdMS_TO_TICKS(20));
    }
}