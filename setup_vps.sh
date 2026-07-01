#!/bin/bash
# setup_vps.sh - Script to automatically set up the attendance bot dependencies on Ubuntu VPS

echo "=========================================="
echo " Starting Attendance Bot VPS Setup"
echo "=========================================="

# 1. Update system packages
echo "[1/4] Updating package lists..."
sudo apt update && sudo apt upgrade -y

# 2. Install essential packages (Python3, pip, wget, tmux)
echo "[2/4] Installing Python, pip, tmux, and wget..."
sudo apt install -y python3-pip python3-venv wget tmux curl libxss1 libappindicator1 libgconf-2-4 libnspr4 libnss3 libx11-xcb1 libxtst6 libxrandr2 libasound2 libatk1.0-0 libc6 libcairo2 libcups2 libdbus-1-3 libexpat1 libfontconfig1 libgcc1 libgdk-pixbuf2.0-0 libglib2.0-0 libgtk-3-0 libpango-1.0-0 libpangocairo-1.0-0 libstdc++6 libxcomposite1 libxcursor1 libxdamage1 libxext6 libxfixes3 libxi6 libxrender1 libxss1 libxtst6 xdg-utils

# 3. Install Google Chrome (for headless Selenium)
echo "[3/4] Downloading and installing Google Chrome..."
wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install ./google-chrome-stable_current_amd64.deb -y
rm google-chrome-stable_current_amd64.deb

# 4. Install Python libraries
echo "[4/4] Installing python libraries..."
pip3 install --upgrade pip
pip3 install selenium webdriver-manager plyer

echo "=========================================="
echo " Setup Completed Successfully!"
echo "=========================================="
echo ""
echo "To run the bot in the background:"
echo "1. Run: tmux new -s attendance_bot"
echo "2. Run: python3 attendance_bot.py"
echo "3. Detach from tmux by pressing: Ctrl + B, then D"
echo ""
echo "To reattach to the session later: tmux attach -t attendance_bot"
echo "=========================================="
