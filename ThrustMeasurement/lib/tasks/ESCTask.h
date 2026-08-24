#include "MyEsc.h"

#ifndef ESC_TASK_DEBUG_ENABLE
#define ESC_TASK_DEBUG_ENABLE 0
#endif

#if ESC_TASK_DEBUG_ENABLE
#define ESC_TASK_DEBUG_PRINT(...) Serial.print(__VA_ARGS__)
#define ESC_TASK_DEBUG_PRINTLN(...) Serial.println(__VA_ARGS__)
#define ESC_TASK_DEBUG_PRINTF(...) Serial.printf(__VA_ARGS__)
#else
#define ESC_TASK_DEBUG_PRINT(...)
#define ESC_TASK_DEBUG_PRINTLN(...)
#define ESC_TASK_DEBUG_PRINTF(...)
#endif

#define ESC_PIN 12

CUHAR::ESC myEsc(ESC_PIN);
const int MIN_PWM = 0;
const int MAX_PWM = 4095;

const uint32_t PID_PERIOD_MS = 1;
const float CURRENT_FILTER_ALPHA = 0.2f;
const float INTEGRAL_MIN = -300.0f;
const float INTEGRAL_MAX = 300.0f;
const float PWM_STEP_UP = 60.0f;

void escControlTask(void *pvParameters)
{
    ESC_TASK_DEBUG_PRINTLN("ESC task started! Arming...");
    // Arming sequence: ส่ง min signal 1 วินาที เพื่อให้ ESC arm ตัวเอง
    vTaskDelay(pdMS_TO_TICKS(1000));
    ESC_TASK_DEBUG_PRINTLN("ESC armed!");

    float outputPwm = 0.0f;
    float filteredCurrent = 0.0f;
    float integral = 0.0f;
    float previousError = 0.0f;
    const float dt = PID_PERIOD_MS / 1000.0f;

    for (;;)
    {
        if(globalData.isRunning){
            const float maxCurrent = max(globalData.maxCurrent, 0.1f);
            const float pidKp = globalData.Kp;
            const float pidKi = globalData.Ki;
            const float pidKd = globalData.Kd;

            const float commandPwm = (float)constrain(globalData.throttle, MIN_PWM, MAX_PWM);

            // Low-pass filter current to reduce measurement noise.
            filteredCurrent = (CURRENT_FILTER_ALPHA * globalData.current) + ((1.0f - CURRENT_FILTER_ALPHA) * filteredCurrent);

            const float error = maxCurrent - filteredCurrent;
            const float derivative = (error - previousError) / dt;

            integral += error * dt;
            integral = constrain(integral, INTEGRAL_MIN, INTEGRAL_MAX);

            const float pid = (pidKp * error) + (pidKi * integral) + (pidKd * derivative);
            outputPwm += pid;

            outputPwm = constrain(outputPwm, (float)MIN_PWM, commandPwm);

        

            const int value = (int)outputPwm;
            myEsc.write(value);
            ESC_TASK_DEBUG_PRINTF(
                "ThrottleCmd=%d, PWMOut=%d, Current=%.2f A, Max=%.2f, Kp=%.2f, Ki=%.2f, Kd=%.2f\n",
                (int)commandPwm,
                value,
                filteredCurrent,
                maxCurrent,
                pidKp,
                pidKi,
                pidKd);

            previousError = error;
        }else{
            // ส่ง min signal ตลอดเพื่อรักษาสถานะ armed
            myEsc.write(0);
            outputPwm = 0.0f;
            filteredCurrent = 0.0f;
            integral = 0.0f;
            previousError = 0.0f;
        }
        vTaskDelay(pdMS_TO_TICKS(PID_PERIOD_MS));
    }
}