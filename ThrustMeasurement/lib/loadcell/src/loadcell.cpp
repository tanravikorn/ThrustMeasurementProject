#include "loadcell.h"


CUHAR::Loadcell::Loadcell(const int DT, const int SCK){
    MyLoadCell.begin(DT, SCK);
    MyLoadCell.set_scale(calibrate);
    MyLoadCell.set_offset(offset);
    setZero();
}

void CUHAR::Loadcell::setCalibrate(const int cal){
    calibrate = cal;
    MyLoadCell.set_scale(calibrate);
}

void CUHAR::Loadcell::setZero(){
    MyLoadCell.tare();
}
        
#define G_CONSTANT 9.80665 / 1000.0f    
float CUHAR::Loadcell::Read(){
    if (MyLoadCell.is_ready()) {
        // int raw = MyLoadCell.read_average(100);
        // return raw;
        float value = MyLoadCell.get_units(1);
        return value * G_CONSTANT;
        // //Serial.println("bannnnn");
    }
    //Serial.println("tannnn");
    return NAN;

}