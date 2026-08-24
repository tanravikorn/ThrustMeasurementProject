#include <Arduino.h>
#include "INA226Task.h"
#include "ESCTask.h"
#include "LoadcellTask.h"
#include "IRTask.h"
#include "serialReceiveTask.h"
#include "serialSendTask.h"

void setup() {
  Serial.begin(115200);
  delay(100);
  xTaskCreatePinnedToCore(escControlTask,    "ESCcontrol",   8192, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(loadcellTask,      "loadcell",     8192, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(INA226Task,        "INA226Task",   8192, NULL, 1, NULL, 1);
  xTaskCreatePinnedToCore(IRSensorTask,      "IRSensorTask", 4096, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(serialReceiveTask, "serialRecv", 4096, NULL, 1, NULL, 0);
  xTaskCreatePinnedToCore(serialSendTask, "serialSend", 4096, NULL, 1, NULL, 0);
  delay(100);
}


void loop() {
  delay(1000);
}
