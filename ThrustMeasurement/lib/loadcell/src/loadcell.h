#ifndef loadcell_lib
#define loadcell_lib
#include <Arduino.h>
#include "HX711.h"

namespace CUHAR{
    class Loadcell{
        private:
            float calibrate = 438.3702181;
            float offset = 520311;
            HX711 MyLoadCell;
        public:
            Loadcell(const int DT, const int SCK);
            void setCalibrate(const int cal);
            void setZero();
            float Read();

    };
}

#endif