#include <Arduino.h>
#include "globalData.h"

void serialSendTask(void *pvParameters)
{
    (void)pvParameters;

    unsigned long lastSend = 0;
    const unsigned long sendIntervalMs = 10;

    for (;;)
    {
        const unsigned long now = millis();
        if (now - lastSend >= sendIntervalMs)
        {
            lastSend = now;
            Serial.printf(
                "DATA,%.3f,%.3f,%.3f,%.3f,%d\n",
                globalData.current,
                globalData.voltage,
                globalData.thrust,
                globalData.power,
                globalData.rpm);
        }

        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
