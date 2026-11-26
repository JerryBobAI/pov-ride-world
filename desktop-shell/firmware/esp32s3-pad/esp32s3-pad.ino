// OTHERWORLD RIDE ESP32-S3 双摇杆遥控器 —— BLE HID 手柄(standard mapping)
// 物理布局(用户裁决 2026-11-26):左摇杆 X=左右转向 | 右摇杆 Y=上加速/下减速 | 左键=跳(Space) | 右键=扔石/刺(KeyF) | Y 键=切换(KeyG)
//
// 依赖(Arduino IDE 库管理器安装):
//   - ESP32-BLE-Gamepad (T-vK, v1.6+)   https://github.com/lemmingDev/ESP32-BLE-Gamepad
// 板选:ESP32S3 Dev Module
//
// 识别保证(关键):轴序必须 X/Y=左摇杆、Z/Rz=右摇杆 → Chromium 归一为 standard mapping,
// 桌面壳的 pad 桥按 axes[0]=左X(转向)/axes[1]=左Y(油门别名)/axes[3]=右Y(油门) 读。
// 配对:Mac「系统设置→蓝牙」出现 "OWR Pad" 点连接;Windows 蓝牙添加设备。配对一次,壳启动自动重连。
//
// 状态:草稿,未编译(开发机无 Arduino 工具链);烧录前按接线改引脚、进 setup 后静置摇杆完成中值校准。

#include <BleGamepad.h>

BleGamepad pad("OWR Pad", "baoxiehao", 100);

// ---- 接线(按实际接线改) ----
constexpr int PIN_LX = 4;   // 左摇杆水平  (ADC)
constexpr int PIN_LY = 5;   // 左摇杆垂直  (ADC)
constexpr int PIN_RX = 6;   // 右摇杆水平  (ADC,布局不用,报中值)
constexpr int PIN_RY = 7;   // 右摇杆垂直  (ADC)
constexpr int PIN_BTN_L = 15;   // 左键=跳     (对地,INPUT_PULLUP)
constexpr int PIN_BTN_R = 16;   // 右键=扔石/刺
constexpr int PIN_BTN_Y = 17;   // Y 键=切换

// ---- 校准/手感 ----
constexpr int CAL_N = 64;       // 开机中值采样帧数(校准期间摇杆必须居中)
constexpr int SPAN = 1800;      // 满偏 ADC 增量(12bit 全程 4095,摇杆典型可用幅值 ~1800,按手感调)
constexpr int DZ = 120;         // 固件死区 ≈7%;壳端另有 0.35 迟滞=双保险
constexpr int DEBOUNCE = 30;    // 按键防抖 ms

// 方向符号:standard mapping 要求 左=负/上=负;摇杆模块方向反了就把对应 FLIP 改 true
constexpr bool FLIP_LX = false, FLIP_LY = false, FLIP_RY = false;

int midLX, midLY, midRX, midRY;
bool bL = false, bR = false, bY = false;
uint32_t tBtn = 0;

int cal(int pin) {
  int64_t s = 0;
  for (int i = 0; i < CAL_N; i++) { s += analogRead(pin); delay(4); }
  return (int)(s / CAL_N);
}

int axisOf(int raw, int mid, bool flip) {
  int v = raw - mid;
  if (abs(v) < DZ) return 0;
  int32_t scaled = ((int32_t)abs(v) - DZ) * 32767 / (SPAN - DZ);
  int out = (int)constrain(scaled, 0, 32767);
  if (v < 0) out = -out;
  return flip ? -out : out;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(PIN_BTN_L, INPUT_PULLUP);
  pinMode(PIN_BTN_R, INPUT_PULLUP);
  pinMode(PIN_BTN_Y, INPUT_PULLUP);
  midLX = cal(PIN_LX); midLY = cal(PIN_LY); midRX = cal(PIN_RX); midRY = cal(PIN_RY);
  pad.begin();
  // BleGamepad 默认即 4 轴+hat+16 键布局(X/Y/Z/Rz 顺序);若库版本无 setLeftThumb,用
  // pad.setAxes(x, y, z, rz, 0, 0, HAT_CENTER) 等价替换(轴序约定同上)。
  delay(300);
}

void loop() {
  if (!pad.isConnected()) { delay(300); return; }   // 未连接省电,连上自动恢复

  int lx = axisOf(analogRead(PIN_LX), midLX, FLIP_LX);   // → HID X  (壳:axes[0] 转向)
  int ly = axisOf(analogRead(PIN_LY), midLY, FLIP_LY);   // → HID Y  (壳:axes[1] 油门别名)
  int rx = axisOf(analogRead(PIN_RX), midRX, false);     // → HID Z  (壳:axes[2] 不用)
  int ry = axisOf(analogRead(PIN_RY), midRY, FLIP_RY);   // → HID Rz (壳:axes[3] 油门;上=负)
  pad.setLeftThumb(lx, ly);
  pad.setRightThumb(rx, ry);

  if (millis() - tBtn >= DEBOUNCE) {   // 按下=LOW;press/release 按键号 0 起=Chromium buttons[i]
    bool l = digitalRead(PIN_BTN_L) == LOW;
    bool r = digitalRead(PIN_BTN_R) == LOW;
    bool y = digitalRead(PIN_BTN_Y) == LOW;
    if (l != bL) { bL = l; l ? pad.press(0) : pad.release(0); }       // → Space 跳
    if (r != bR) { bR = r; r ? pad.press(1) : pad.release(1); }       // → KeyF 扔石/刺
    if (y != bY) { bY = y; y ? pad.press(2) : pad.release(2); }       // → KeyG 切换
    tBtn = millis();
  }

  delay(5);   // ~200Hz 上报,远超手速;BLE 实际节流由连接参数决定
}
