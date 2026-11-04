const int trigPin = 3;
const int echoPin = 2;

void setup() {
  Serial.begin(9600);
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
}

void loop() {
  // Ultrasonic
  long duration;
  int distance;
  digitalWrite(trigPin, LOW); delayMicroseconds(2);
  digitalWrite(trigPin, HIGH); delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  duration = pulseIn(echoPin, HIGH, 30000);
  distance = duration * 0.034 / 2;
  if (distance == 0 || distance > 400) distance = 400; 

  // Force Sensors
  int foot_BL = analogRead(A0);
  int foot_ML = analogRead(A1);
  int foot_FL = analogRead(A2);
  int foot_FR = analogRead(A3);
  int foot_MR = analogRead(A4);
  int foot_BR = analogRead(A5);

  // Send Data Package to Pico
  Serial.print("DATA:");
  Serial.print(distance);
  Serial.print(",");

  Serial.print(foot_BL);
  Serial.print(",");
  Serial.print(foot_ML);
  Serial.print(",");
  Serial.print(foot_FL);
  Serial.print(",");

  Serial.print(foot_BR);
  Serial.print(",");
  Serial.print(foot_MR);
  Serial.print(",");
  Serial.println(foot_FR);

  delay(100); // Update 10 times a second
}