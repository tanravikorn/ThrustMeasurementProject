#ifndef globalData_h
#define globalData_h

struct globalData_h
{
    float thrust = 0.0;
    float current = 0.0;
    float voltage = 0.0;
    float power = 0.0;
    int rpm = 0;
    int throttle = 0;
    bool isRunning = false;
    bool setZero = false;

    // Runtime-tunable ESC current limiter parameters.
    float maxCurrent = 15.0f;
    float Kp = 35.0f;
    float Ki = 8.0f;
    float Kd = 6.0f;
} globalData;

#endif
