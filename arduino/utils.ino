#include "config.h"

void debugMessage(const char* msg) {
    Serial.print("[DEBUG] ");
    Serial.println(msg);
}