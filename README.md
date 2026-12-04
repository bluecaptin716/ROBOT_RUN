# ROBOT RUN

파란 로봇을 조종해 공장 오른쪽 끝의 **EXIT**에 도착하세요. 다음 바퀴에도 상자와 구덩이는 같은 자리에 있습니다. 달라지는 것은 빨간 순찰 로봇 여섯 마리의 배치입니다. 얼마나 많은 스테이지를 통과했는지보다 **어디까지 살아서 도달했는지**가 최고 기록이 됩니다.

![실제 게임의 시작 화면과 공중 사격 장면](docs/preview.png)

## Windows에서 시작하기

PowerShell에서 Python과 Git을 설치합니다. Python이 이미 있다면 Tcl/Tk를 포함한 Python 3 환경을 사용하면 됩니다. 여기서는 3.12를 예로 듭니다. [Windows용 Python](https://www.python.org/downloads/windows/)

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Git.Git -e
```

새 PowerShell을 열고 ZIP을 풀어 **main.py가 있는 ROBOT_RUN 폴더**로 이동한 뒤 실행합니다. 가상환경을 활성화할 필요 없이 그 안의 Python을 직접 사용합니다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

**Enter**를 누르면 STAGE 1입니다. 기본 창은 480×480입니다. LCD와 같은 크기로 보려면 마지막 명령에 `--scale 1`을 붙이세요. 배율은 1~4를 지원합니다. VS Code에서는 이 폴더를 열고 **Python: Select Interpreter**에서 `.venv`를 선택한 뒤 `main.py`를 실행할 수 있습니다.

## 조작

| 동작 | Windows | 예제 조이스틱 |
|---|---|---|
| 시작 | Enter 또는 Space | 가운데 누름 |
| 좌우 이동 | A / D 또는 ← / → | 좌 / 우 |
| 점프 | Space / W / ↑ | 위 |
| 사격 | Z 또는 J | 가운데 누름 또는 아래 |
| 게임 오버 후 재시작 | R | 가운데 누름 |
| 종료 | Esc 또는 창 닫기 | 실행한 SSH 터미널에서 Ctrl+C |

이동하면서 점프할 수 있고, 발사 버튼을 누르고 있으면 공중에서도 0.25초 간격으로 연사합니다. 점프는 버튼을 새로 누를 때 시작합니다. 상자 위에 올라설 수 있고 높은 발판은 아래에서 뛰어올라 착지할 수 있습니다.

## 게임 규칙과 기록

- 체력 5칸으로 출발합니다. 적과 접촉하면 한 칸을 잃고 1초간 깜박이며 무적 상태가 됩니다. 체력이 0이 되거나 구덩이 아래로 떨어지면 게임 오버입니다.
- 적은 체력이 2이며 총알 두 발로 처치할 수 있습니다. 피해서 지나가도 됩니다. 총알은 상자와 발판에 막힙니다.
- 1,408픽셀 길이의 공장에는 구덩이 세 곳이 있습니다. 스테이지마다 안전한 바닥 구간 여섯 곳을 뽑고 구간 안에서 순찰 시작점을 정합니다. 시작 위치와 출구 앞에는 여유 공간이 있습니다.
- EXIT에 닿으면 월드가 멈추고 클리어 표시 0.5초 후 **3 → 2 → 1**을 각 1초간 표시합니다. 다음 스테이지는 시작점에서 남은 체력으로 시작합니다. 적과 총알 목록은 새로 준비합니다.
- 화면 상단의 **STAGE**는 현재 도달한 번호, **BEST**는 역대 최고 도달 번호입니다. 예를 들어 STAGE 2에 들어가는 순간 종료해도 최고 기록은 2입니다. 재시작하면 STAGE 1과 체력 5로 돌아갑니다.
- 기록은 사용자 홈의 `.robot_run/record.json`에 저장합니다. Windows에서는 `%USERPROFILE%\.robot_run\record.json`입니다. 첫 실행에는 자동 생성되며 PC와 Pi는 각자 기록을 관리합니다.

## GitHub에 올리기

이 프로젝트의 비공개 저장소는 [bluecaptin716/ROBOT_RUN](https://github.com/bluecaptin716/ROBOT_RUN)입니다. PC를 바꿀 때는 해당 저장소를 clone하면 이력이 함께 내려옵니다. 이미 clone한 폴더에서 수정한 뒤에는 다음 명령을 사용합니다.

```sh
git status
git add .
git commit -m "Update ROBOT RUN"
git push
```

ZIP에서 **자기 계정의 새 저장소**로 시작하려면 GitHub에서 빈 저장소를 하나 만드세요. 이름은 `ROBOT_RUN`으로 하고 README 자동 추가는 해제합니다. 아래의 `YOUR_ACCOUNT`를 본인 GitHub 아이디로 바꿉니다. Git을 처음 사용한다면 커밋 전에 `git config user.name "이름"`과 `git config user.email "이메일"`로 작성자를 설정하세요.

```sh
git init -b main
git add .
git commit -m "Add ROBOT RUN"
git remote add origin https://github.com/YOUR_ACCOUNT/ROBOT_RUN.git
git push -u origin main
```

## Ubuntu에서 Raspberry Pi 4에 연결하기

아래 예시는 **Ubuntu를 접속용 PC**, **Raspberry Pi OS를 게임 실행 OS**로 사용합니다. Pi에서 SSH와 SPI를 먼저 활성화하세요. Raspberry Pi Imager에서 SSH·사용자·네트워크를 설정하거나 Pi에서 `sudo raspi-config`의 **Interface Options**를 사용할 수 있습니다. [Raspberry Pi 원격 접속](https://www.raspberrypi.com/documentation/computers/remote-access.html) · [Adafruit의 Raspberry Pi 설치 안내](https://learn.adafruit.com/circuitpython-on-raspberrypi-linux/installing-circuitpython-on-raspberry-pi)

Ubuntu 터미널에서 아래 명령을 실행합니다. `PI_USER`와 `PI_ADDRESS`는 Pi를 설정할 때 정한 사용자 이름과 실제 IP 또는 호스트 이름입니다.

```sh
ssh PI_USER@PI_ADDRESS
```

VS Code를 사용한다면 Ubuntu에 **Remote - SSH** 확장을 설치하고 **Remote-SSH: Connect to Host...**에서 같은 주소를 입력합니다. 이후 명령은 **Pi에 접속한 터미널**에서 실행합니다. [VS Code Remote - SSH](https://code.visualstudio.com/docs/remote/ssh)

```sh
sudo apt update
sudo apt install -y git python3-venv python3-dev python3-pip python3-pil python3-numpy python3-rpi.gpio python3-spidev
git clone https://github.com/bluecaptin716/ROBOT_RUN.git
cd ROBOT_RUN
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements-pi.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python main.py --pi
```

비공개 저장소를 clone하려면 **Pi에서도** 저장소 접근 권한이 필요합니다. HTTPS에서 자격 증명을 요구하면 본인 GitHub 사용자 이름과 해당 저장소 읽기 권한이 있는 개인 액세스 토큰으로 인증하세요. Pi의 공개 키를 GitHub에 등록했다면 clone 주소로 `git@github.com:bluecaptin716/ROBOT_RUN.git`을 사용할 수 있습니다. [GitHub의 원격 저장소 인증 안내](https://docs.github.com/en/get-started/git-basics/about-remote-repositories)

다음 실행부터는 Pi의 프로젝트 폴더에서 `git pull --ff-only`로 새 버전을 받고 `.venv/bin/python main.py --pi`를 실행합니다. 의존성이 바뀐 경우 requirements 설치 명령도 다시 실행하세요.

### 예제 LCD와 GPIO 연결

`--pi`는 제공된 **240×240 SPI ST7789**, **회전 0°**, **24MHz** 설정을 선택합니다. `board.SPI()`가 기본 SPI 버스를 사용하고, `lcd.image(frame)`이 RGB 프레임을 전송합니다. 버튼은 내부 풀업을 걸어 누르면 LOW가 되는 결선입니다. 아래 D 번호는 BCM GPIO 번호입니다.

| 예제 기능 | Blinka 핀 |
|---|---|
| LCD 칩 선택 / 데이터·명령 / 리셋 | CE0 / D25 / D24 |
| 백라이트 | D26 (HIGH로 켬) |
| 위 / 아래 | D17 / D22 |
| 오른쪽 / 왼쪽 | D27 / D23 |
| 가운데 | D4 |

실제 모듈의 전원·GND·SPI 결선과 핀 표기가 예제와 맞는지 확인한 뒤 실행하세요. 화면 방향이나 표시 시작점이 다른 ST7789 제품은 해당 제품의 회전·오프셋 설정을 `pi_display.py`의 생성자에서 조정합니다. 다른 LCD 드라이버를 쓰려면 같은 파일의 초기화와 `show(image)`를 교체합니다. 물리·스테이지·렌더러는 두 기기가 공유합니다. SPI 장치가 열리지 않으면 Pi에서 `ls /dev/spidev*`와 실행 사용자의 SPI/GPIO 접근 권한을 확인하세요. [Adafruit RGB Display API](https://docs.circuitpython.org/projects/rgb_display/en/latest/api.html)

## 이미지와 소리 교체

제공된 플레이어 11장·적 7장·총알·공장 배경을 포함했습니다. `assets/player/`에서 같은 이름의 투명 PNG를 교체한 후 게임을 다시 실행하세요. 플레이어 원본은 오른쪽을 바라보며, 렌더러가 왼쪽 프레임을 만들어 둡니다. 표시 크기는 32×32 기준이며 최근접 이웃 방식으로 크기를 맞추고 발바닥을 정렬합니다. 누락되거나 읽을 수 없는 이미지는 터미널에 경로를 표시하고 임시 이미지로 대체합니다.

| 폴더 | 파일 |
|---|---|
| `assets/player/` | `player_idle.png`, `player_walk_01~03.png`, `player_jump_start.png`, `player_jump_up.png`, `player_jump_down.png`, `player_shoot_idle.png`, `player_shoot_walk_01~02.png`, `player_shoot_jump.png` |
| `assets/enemy/` | `enemy_red_idle.png`, `enemy_red_walk_left_01~03.png`, `enemy_red_walk_right_01~03.png` |
| `assets/effects/` | `bullet.png` |
| `assets/background/` | `factory.png`은 제공한 공장 원본이며 화면에서는 배경 명암을 낮춥니다. `floor.png`, `platform.png`, `crate.png`, `font.png`는 바닥·발판·상자·픽셀 글꼴입니다. |

오디오는 선택 사항입니다. 사용할 권한이 있는 파일을 `assets/sound/`에 넣으세요. `bgm.ogg`는 반복 재생하고 `jump.ogg`, `shoot.ogg`, `hurt.ogg`, `clear.ogg`는 해당 동작 때 재생합니다. 같은 이름의 WAV도 지원하며 둘 다 있으면 OGG를 사용합니다. 음원은 동봉하지 않았습니다.

오디오 재생에는 **FFmpeg의 ffplay**가 필요합니다. Windows는 `winget install --id Gyan.FFmpeg -e`, Pi는 `sudo apt install ffmpeg`로 설치한 뒤 새 터미널에서 `ffplay -version`으로 확인하세요. 소리 없이 플레이할 때는 설치를 건너뛰어도 됩니다. [FFplay 사용 설명서](https://ffmpeg.org/ffplay.html)

## 코드 읽는 순서

| 파일 | 역할 |
|---|---|
| `main.py` | 시작점, Tk 창, 60Hz 고정 물리와 20FPS 목표 출력 |
| `input_handler.py`, `pi_display.py` | 키보드·GPIO를 같은 입력으로 변환, LCD로 출력 |
| `game.py` | START → PLAYING → STAGE_CLEAR → COUNTDOWN → PLAYING, 사망·재시작 처리 |
| `game_object.py`, `player.py`, `enemy.py`, `bullet.py` | 위치·사각형 충돌, 플레이어·적·총알의 동작 |
| `stage.py`, `settings.py` | 고정 지형·안전한 순찰 구간, 속도·점프·무적 시간 |
| `renderer.py`, `sound.py` | PNG 로딩과 픽셀 화면 구성, 선택 음원 재생 |
| `record.py` | 최고 기록 읽기와 JSON 저장 |
| `tests/` | 자동 기능 테스트, 21개 스테이지 입력 리플레이, Windows 창 테스트 |
| `requirements.txt`, `requirements-pi.txt` | PC용 Pillow 및 Pi용 하드웨어 의존성 |

참고 프로젝트 `oop_game_project-main`에서 캐릭터의 위치·크기, 월드 갱신, 입력 처리를 나누는 방식을 가져왔습니다. 게임 라이브러리 금지 조건에 따라 창에는 Tkinter, 그림에는 Pillow를 사용합니다. 충돌·중력·횡스크롤·스테이지 전환은 Python 코드로 구현했습니다.

## 테스트 실행

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tests\desktop_smoke.py
```

첫 명령은 창 없이 실행됩니다. 두 번째 명령은 실제 창을 잠깐 열고 Tk 키 이벤트로 시작·이동·점프·사격·종료를 점검합니다. 테스트는 임시 기록을 사용합니다. 실행 환경, 연속 통과 결과, 실제 하드웨어에서 남은 확인 항목은 [테스트 결과](TEST_RESULTS.md)에 정리했습니다.
