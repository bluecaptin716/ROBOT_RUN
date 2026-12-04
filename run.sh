#!/bin/bash
set -e

cd -- "$(dirname -- "$0")"

packages=(python3-pil python3-numpy python3-gpiozero python3-lgpio python3-spidev)
missing=()
for package in "${packages[@]}"; do
    status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
    if [[ "$status" != installed ]]; then
        missing+=("$package")
    fi
done

if (( ${#missing[@]} > 0 )); then
    echo "게임 실행에 필요한 패키지를 설치합니다."
    if ! sudo apt-get update || ! sudo apt-get install -y "${missing[@]}"; then
        echo "패키지를 설치하지 못했습니다. 인터넷 연결과 위 오류를 확인한 후 bash run.sh를 다시 실행하세요." >&2
        exit 1
    fi
fi

if [[ ! -c /dev/spidev0.0 ]]; then
    echo "LCD에 사용할 SPI를 켭니다."
    if ! sudo raspi-config nonint do_spi 0; then
        echo "SPI를 켜지 못했습니다. sudo raspi-config에서 SPI를 켠 후 bash run.sh를 다시 실행하세요." >&2
        exit 1
    fi
    if [[ ! -c /dev/spidev0.0 ]]; then
        echo "SPI 설정을 적용하려면 sudo reboot로 재부팅한 후 bash run.sh를 다시 실행하세요." >&2
        exit 1
    fi
fi

exec /usr/bin/python3 main.py "$@"
