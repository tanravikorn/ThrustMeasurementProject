#include <Arduino.h>
#include "globalData.h"
#include "taskHandles.h"

namespace
{
    void handleSerialCommand(String command)
    {
        command.trim();
        if (command.length() == 0)
        {
            return;
        }

        String normalized = command;
        normalized.replace(",", " ");

        float kp = 0.0f;
        float ki = 0.0f;
        float kd = 0.0f;

        if (sscanf(normalized.c_str(), "PID %f %f %f", &kp, &ki, &kd) == 3)
        {
            globalData.Kp = kp;
            globalData.Ki = ki;
            globalData.Kd = kd;
            Serial.printf("ACK,PID,%.4f,%.4f,%.4f\n", globalData.Kp, globalData.Ki, globalData.Kd);
            return;
        }

        int throttle = 0;
        if (sscanf(normalized.c_str(), "THROTTLE %d", &throttle) == 1)
        {
            if (throttle < 0)
            {
                throttle = 0;
            }
            if (throttle > 4095)
            {
                throttle = 4095;
            }
            globalData.throttle = throttle;
            Serial.printf("ACK,THROTTLE,%d\n", globalData.throttle);
            return;
        }

        String upper = command;
        upper.toUpperCase();

        if (upper == "START")
        {
            globalData.isRunning = true;
            Serial.println("ACK,START");
            return;
        }
        if (upper == "STOP")
        {
            globalData.isRunning = false;
            Serial.println("ACK,STOP");
            return;
        }
        if (upper == "ZERO")
        {
            if (gLoadcellTaskHandle != nullptr)
            {
                xTaskNotifyGive(gLoadcellTaskHandle);
            }
            Serial.println("ACK,ZERO");
            return;
        }

        Serial.printf("ERR,UNKNOWN,%s\n", command.c_str());
    }
}

void serialReceiveTask(void *pvParameters)
{
    (void)pvParameters;

    String serialBuffer = "";

    for (;;)
    {
        while (Serial.available() > 0)
        {
            char c = (char)Serial.read();

            if (c == '\n' || c == '\r')
            {
                handleSerialCommand(serialBuffer);
                serialBuffer = "";
            }
            else
            {
                serialBuffer += c;
                if (serialBuffer.length() > 200)
                {
                    serialBuffer = "";
                    Serial.println("ERR,LINE_TOO_LONG");
                }
            }
        }

        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
