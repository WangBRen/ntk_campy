// Arduino sketch to generate precision square wave using hardware Timer1
// Communicates with Python script via serial
// Resets pin to LOW when STOP command is received
// Uses hardware timer interrupts for exact frequency generation

const int DEFAULT_PIN = 2;
const unsigned long DEFAULT_FREQUENCY = 80; // Hz

// Hardware timer settings
const unsigned long CPU_FREQ = 16000000UL; // 16MHz for most Arduino boards
const int TIMER_PRESCALER = 8; // Options: 1, 8, 64, 256, 1024

int wavePin = DEFAULT_PIN;
bool waveRunning = false;
volatile bool pinState = LOW;

// Clock calibration factor (default 1.0 = no calibration)
// Can be adjusted if your Arduino clock is not exactly 16MHz
// Example: If measuring 60.04Hz when expecting 60Hz, set to 1.000667 (60.04/60.0)
float clockCalibration = 1.0;

void setup() {
  Serial.begin(9600);
  pinMode(wavePin, OUTPUT);
  digitalWrite(wavePin, LOW);
  
  // Disable Timer1 interrupts initially
  TIMSK1 = 0;
  
  Serial.println("Arduino Hardware Timer Square Wave Generator Ready");
  Serial.println("Commands:");
  Serial.println("  SQWAVE,pin,frequency - Start square wave");
  Serial.println("  STOP - Stop square wave");
  Serial.println("  CALIBRATE,factor - Set clock calibration (e.g., 1.000667)");
  Serial.print("CPU Frequency: ");
  Serial.print(CPU_FREQ / 1000000);
  Serial.println(" MHz");
  Serial.print("Calibration Factor: ");
  Serial.println(clockCalibration, 6);
}

void loop() {
  // Check for serial commands
  if (Serial.available() > 0) {
    handleSerialCommand();
  }
}

// Timer1 compare match interrupt - toggles the pin
ISR(TIMER1_COMPA_vect) {
  pinState = !pinState;
  digitalWrite(wavePin, pinState);
}

void handleSerialCommand() {
  String command = Serial.readStringUntil('\n');
  command.trim();
  
  if (command.startsWith("SQWAVE")) {
    // Parse command: SQWAVE,pin,frequency
    int firstComma = command.indexOf(',');
    int secondComma = command.indexOf(',', firstComma + 1);
    
    if (firstComma != -1 && secondComma != -1) {
      int pin = command.substring(firstComma + 1, secondComma).toInt();
      int frequency = command.substring(secondComma + 1).toInt();
      
      setupSquareWave(pin, frequency);
      Serial.println("Square wave started: Pin " + String(pin) + 
                     ", Frequency: " + String(frequency) + "Hz");
    } else {
      Serial.println("ERROR: Invalid command format. Use: SQWAVE,pin,frequency");
    }
  } 
  else if (command.equals("STOP")) {
    stopSquareWave();
    Serial.println("Square wave stopped - Pin " + String(wavePin) + " set to LOW");
  }
  else if (command.startsWith("CALIBRATE")) {
    // Parse command: CALIBRATE,factor
    int comma = command.indexOf(',');
    
    if (comma != -1) {
      float factor = command.substring(comma + 1).toFloat();
      
      if (factor > 0.9 && factor < 1.1) {
        clockCalibration = factor;
        Serial.print("Clock calibration set to: ");
        Serial.println(clockCalibration, 6);
        Serial.println("Restart square wave for calibration to take effect");
      } else {
        Serial.println("ERROR: Calibration factor must be between 0.9 and 1.1");
      }
    } else {
      Serial.println("ERROR: Invalid command format. Use: CALIBRATE,factor");
    }
  }
  else {
    Serial.println("ERROR: Unknown command. Use SQWAVE, STOP, or CALIBRATE");
  }
}

void setupSquareWave(int pin, int frequency) {
  // Stop current wave first
  stopSquareWave();
  
  // Validate parameters
  if (frequency <= 0 || frequency > 8000) {
    Serial.println("ERROR: Frequency must be between 1-8000 Hz");
    return;
  }
  
  if (pin < 2 || pin > 13) {
    Serial.println("ERROR: Pin must be between 2-13");
    return;
  }
  
  // Calculate timer compare value
  // Timer frequency = CPU_FREQ / PRESCALER
  // Compare match frequency = Timer frequency / (OCR1A + 1)
  // For square wave: toggle every half period, so compare match = 2 * target_frequency
  
  float timerFreq = (float)CPU_FREQ / (float)TIMER_PRESCALER;
  float compareMatchFreq = 2.0 * frequency * clockCalibration;
  unsigned int compareValue = (unsigned int)((timerFreq / compareMatchFreq) - 1.0);
  
  // Validate compare value fits in 16-bit register
  if (compareValue > 65535) {
    Serial.println("ERROR: Frequency too low for current prescaler");
    return;
  }
  
  // Set new parameters
  wavePin = pin;
  pinMode(wavePin, OUTPUT);
  digitalWrite(wavePin, LOW);
  pinState = LOW;
  
  // Configure Timer1
  noInterrupts(); // Disable interrupts while configuring
  
  TCCR1A = 0; // Clear Timer1 control registers
  TCCR1B = 0;
  TCNT1 = 0;  // Clear timer counter
  
  // Set compare match register
  OCR1A = compareValue;
  
  // Configure Timer1 for CTC mode (Clear Timer on Compare)
  TCCR1B |= (1 << WGM12);
  
  // Set prescaler (CS12:CS11:CS10)
  // Prescaler 8: CS11 = 1
  if (TIMER_PRESCALER == 1) {
    TCCR1B |= (1 << CS10);
  } else if (TIMER_PRESCALER == 8) {
    TCCR1B |= (1 << CS11);
  } else if (TIMER_PRESCALER == 64) {
    TCCR1B |= (1 << CS11) | (1 << CS10);
  } else if (TIMER_PRESCALER == 256) {
    TCCR1B |= (1 << CS12);
  } else if (TIMER_PRESCALER == 1024) {
    TCCR1B |= (1 << CS12) | (1 << CS10);
  }
  
  // Enable Timer1 compare interrupt
  TIMSK1 |= (1 << OCIE1A);
  
  interrupts(); // Re-enable interrupts
  
  waveRunning = true;
  
  // Print debug info
  Serial.print("Timer Compare Value: ");
  Serial.println(compareValue);
  Serial.print("Actual Frequency: ");
  float actualFreq = timerFreq / ((float)compareValue + 1.0) / 2.0;
  Serial.print(actualFreq, 6);
  Serial.println(" Hz");
}

void stopSquareWave() {
  // Disable Timer1 interrupt
  TIMSK1 = 0;
  
  // Stop Timer1
  TCCR1B = 0;
  
  // Reset pin to LOW
  digitalWrite(wavePin, LOW);
  pinState = LOW;
  waveRunning = false;
  
  Serial.println("Timer stopped, pin reset to LOW");
}