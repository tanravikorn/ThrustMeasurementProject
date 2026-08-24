#ifndef LOADCELL_TASK_H
#define LOADCELL_TASK_H

#include "loadcell.h"
#include "globalData.h"
#include "taskHandles.h"

#ifndef LOADCELL_TASK_DEBUG_ENABLE
#define LOADCELL_TASK_DEBUG_ENABLE 0
#endif

#if LOADCELL_TASK_DEBUG_ENABLE
#define LOADCELL_TASK_DEBUG_PRINT(...) Serial.print(__VA_ARGS__)
#define LOADCELL_TASK_DEBUG_PRINTLN(...) Serial.println(__VA_ARGS__)
#define LOADCELL_TASK_DEBUG_PRINTF(...) Serial.printf(__VA_ARGS__)
#else
#define LOADCELL_TASK_DEBUG_PRINT(...)
#define LOADCELL_TASK_DEBUG_PRINTLN(...)
#define LOADCELL_TASK_DEBUG_PRINTF(...)
#endif

#define PIN_DT 26
#define PIN_SCK 27

CUHAR::Loadcell myloadcell(PIN_DT, PIN_SCK);
TaskHandle_t gLoadcellTaskHandle = nullptr;

void loadcellTask(void *pvParameters)
{
    gLoadcellTaskHandle = xTaskGetCurrentTaskHandle();
    myloadcell.setZero();
    for (;;)
    {
        if (ulTaskNotifyTake(pdTRUE, 0) > 0) {
            myloadcell.setZero();
            LOADCELL_TASK_DEBUG_PRINTLN("success set zero");
        }
        float thrust = myloadcell.Read();
        if (!isnan(thrust) )
        {
            globalData.thrust = thrust;
            // Serial.print("Value : ");
            // Serial.println(thrust);
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}

#endif