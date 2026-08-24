#include "INA226.h"
#include "globalData.h"

#ifndef INA226_TASK_DEBUG_ENABLE
#define INA226_TASK_DEBUG_ENABLE 0
#endif

#if INA226_TASK_DEBUG_ENABLE
#define INA226_TASK_DEBUG_PRINT(...) Serial.print(__VA_ARGS__)
#define INA226_TASK_DEBUG_PRINTLN(...) Serial.println(__VA_ARGS__)
#define INA226_TASK_DEBUG_PRINTF(...) Serial.printf(__VA_ARGS__)
#else
#define INA226_TASK_DEBUG_PRINT(...)
#define INA226_TASK_DEBUG_PRINTLN(...)
#define INA226_TASK_DEBUG_PRINTF(...)
#endif

INA226 INA(0x40);

void INA226Task(void *pvParameter)
{

    Wire.begin();

    if (!INA.begin())
    {
        INA226_TASK_DEBUG_PRINTLN("INA226 begin failed!");
        return;
    }

    // INA.setAverage(2);
    INA.setMaxCurrentShunt(40, 0.002); // 40 from current in esc 
    delay(10);
    
    for (;;)
    {
        // read sensors
        // ina226_voltage = INA.getBusVoltage();
        //  float sv = INA.getShuntVoltage_mV();
        // ina226_current = INA.getCurrent();
        // ina226_power = INA.getPower();

        // update global data
        globalData.voltage = INA.getBusVoltage();
        globalData.current = INA.getCurrent();
        globalData.power = INA.getPower();

        delay(1);
    }
}