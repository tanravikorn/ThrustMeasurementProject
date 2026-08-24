#include "MyEsc.h"

CUHAR::ESC::ESC(const int pin){
    Esc.attach(pin, min_pwm, max_pwm);
};

int CUHAR::ESC::write(int value){
    const int speed = map(value, 0, 4095, min_pwm, max_pwm);
    Esc.writeMicroseconds(speed);
    return speed;
}