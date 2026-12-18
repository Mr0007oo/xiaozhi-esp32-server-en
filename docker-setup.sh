#!/bin/sh
# Script author: @VanillaNahida
# This script downloads the files required by the project and creates the necessary directories in one step.
# Currently supports only x86 Ubuntu; other systems have not been tested.

# Define the interrupt handler
handle_interrupt() {
    echo ""
    echo "Installation interrupted by the user (Ctrl+C or Esc)."
    echo "To install again, run this script again."
    exit 1
}

# Handle Ctrl+C
trap handle_interrupt SIGINT

# Handle the Esc key
# Save the terminal settings
old_stty_settings=$(stty -g)
# Make the terminal respond immediately without echoing input
stty -icanon -echo min 1 time 0

# Detect the Esc key in a background process
(while true; do
    read -r key
    if [[ $key == $'\e' ]]; then
        # Esc detected; trigger the interrupt handler
        kill -SIGINT $$
        break
    fi
done) &

# Restore the terminal settings when the script exits
trap 'stty "$old_stty_settings"' EXIT


# Print the colored ASCII art
echo -e "\e[1;32m"  # Set the color to bright green
cat << "EOF"
Script author: @Bilibili Vanilla-Flavored Nahida Cat
 __      __            _  _  _            _   _         _      _      _        
 \ \    / /           (_)| || |          | \ | |       | |    (_)    | |       
  \ \  / /__ _  _ __   _ | || |  __ _    |  \| |  __ _ | |__   _   __| |  __ _ 
   \ \/ // _` || '_ \ | || || | / _` |   | . ` | / _` || '_ \ | | / _` | / _` |
    \  /| (_| || | | || || || || (_| |   | |\  || (_| || | | || || (_| || (_| |
     \/  \__,_||_| |_||_||_||_| \__,_|   |_| \_| \__,_||_| |_||_| \__,_| \__,_|                                                                                                                                                                                                                               
EOF
echo -e "\e[0m"  # Reset the color
echo -e "\e[1;36m  Xiaozhi Server Full Deployment One-Click Installer Ver. 0.2 (Updated Aug 20, 2025) \e[0m\n"
sleep 1



# Check for and install whiptail
check_whiptail() {
    if ! command -v whiptail &> /dev/null; then
        echo "Installing whiptail..."
        apt update
        apt install -y whiptail
    fi
}

check_whiptail

# Show the installation confirmation dialog
whiptail --title "Confirm Installation" --yesno "The Xiaozhi server is about to be installed. Continue?" \
  --yes-button "Continue" --no-button "Exit" 10 50

# Handle the user's selection
case $? in
  0)
    ;;
  1)
    exit 1
    ;;
esac

# Check for root privileges
if [ $EUID -ne 0 ]; then
    whiptail --title "Permission Error" --msgbox "Run this script with root privileges." 10 50
    exit 1
fi

# Check the operating system
if [ -f /etc/os-release ]; then
    . /etc/os-release
    if [ "$ID" != "debian" ] && [ "$ID" != "ubuntu" ]; then
        whiptail --title "System Error" --msgbox "This script supports only Debian and Ubuntu." 10 60
        exit 1
    fi
else
    whiptail --title "System Error" --msgbox "Unable to determine the operating system. This script supports only Debian and Ubuntu." 10 60
    exit 1
fi

# Download a configuration file
check_and_download() {
    local filepath=$1
    local url=$2
    if [ ! -f "$filepath" ]; then
        if ! curl -fL --progress-bar "$url" -o "$filepath"; then
            whiptail --title "Error" --msgbox "Failed to download file: ${filepath}" 10 50
            exit 1
        fi
    else
        echo "File already exists; skipping download: ${filepath}"
    fi
}

# Check whether the application is already installed
check_installed() {
    # Check that the directory exists and is not empty
    if [ -d "/opt/xiaozhi-server/" ] && [ "$(ls -A /opt/xiaozhi-server/)" ]; then
        DIR_CHECK=1
    else
        DIR_CHECK=0
    fi
    
    # Check whether the container exists
    if docker inspect xiaozhi-esp32-server > /dev/null 2>&1; then
        CONTAINER_CHECK=1
    else
        CONTAINER_CHECK=0
    fi
    
    # Both checks passed
    if [ $DIR_CHECK -eq 1 ] && [ $CONTAINER_CHECK -eq 1 ]; then
        return 0  # Installed
    else
        return 1  # Not installed
    fi
}

# Upgrade handling
if check_installed; then
    if whiptail --title "Installation Detected" --yesno "An existing Xiaozhi server installation was detected. Upgrade it?" 10 60; then
        # The user chose to upgrade; clean up the existing installation
        echo "Starting the upgrade..."
        
        # Stop and remove all Docker Compose services
        docker compose -f /opt/xiaozhi-server/docker-compose_all.yml down
        
        # Stop and remove the specified containers, if they exist
        containers=(
            "xiaozhi-esp32-server"
            "xiaozhi-esp32-server-web"
            "xiaozhi-esp32-server-db"
            "xiaozhi-esp32-server-redis"
        )
        
        for container in "${containers[@]}"; do
            if docker ps -a --format '{{.Names}}' | grep -q "^${container}$"; then
                docker stop "$container" >/dev/null 2>&1 && \
                docker rm "$container" >/dev/null 2>&1 && \
                echo "Successfully removed container: $container"
            else
                echo "Container does not exist; skipping: $container"
            fi
        done
        
        # Remove the specified images, if they exist
        images=(
            "ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest"
            "ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:web_latest"
        )
        
        for image in "${images[@]}"; do
            if docker images --format '{{.Repository}}:{{.Tag}}' | grep -q "^${image}$"; then
                docker rmi "$image" >/dev/null 2>&1 && \
                echo "Successfully removed image: $image"
            else
                echo "Image does not exist; skipping: $image"
            fi
        done
        
        echo "Cleanup complete."
        
        # Back up the existing configuration file
        mkdir -p /opt/xiaozhi-server/backup/
        if [ -f /opt/xiaozhi-server/data/.config.yaml ]; then
            cp /opt/xiaozhi-server/data/.config.yaml /opt/xiaozhi-server/backup/.config.yaml
            echo "Backed up the existing configuration file to /opt/xiaozhi-server/backup/.config.yaml"
        fi
        
        # Download the latest configuration files
        check_and_download "/opt/xiaozhi-server/docker-compose_all.yml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml"
        check_and_download "/opt/xiaozhi-server/data/.config.yaml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml"
        
        # Start the Docker services
        echo "Starting the latest version..."
        # Mark the upgrade as complete to skip the download steps below
        UPGRADE_COMPLETED=1
        docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d
    else
          whiptail --title "Skip Upgrade" --msgbox "Upgrade canceled. The current version will remain in use." 10 50
          # Skip the upgrade and continue with the installation steps
    fi
fi


# Check whether curl is installed
if ! command -v curl &> /dev/null; then
    echo "------------------------------------------------------------"
    echo "curl not found; installing..."
    apt update
    apt install -y curl
else
    echo "------------------------------------------------------------"
    echo "curl is already installed; skipping installation."
fi

# Check whether Docker is installed
if ! command -v docker &> /dev/null; then
    echo "------------------------------------------------------------"
    echo "Docker not found; installing..."
    
    # Use a regional mirror instead of the official repository
    DISTRO=$(lsb_release -cs)
    MIRROR_URL="https://mirrors.aliyun.com/docker-ce/linux/ubuntu"
    GPG_URL="https://mirrors.aliyun.com/docker-ce/linux/ubuntu/gpg"
    
    # Install the prerequisite packages
    apt update
    apt install -y apt-transport-https ca-certificates curl software-properties-common gnupg
    
    # Create the keyring directory and add the mirror's signing key
    mkdir -p /etc/apt/keyrings
    curl -fsSL "$GPG_URL" | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    
    # Add the mirror repository
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] $MIRROR_URL $DISTRO stable" \
        > /etc/apt/sources.list.d/docker.list
    
    # Add the official repository key as a fallback in case mirror key verification fails
    apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 7EA0A9C3F273FCD8 2>/dev/null || \
    echo "Warning: Some keys could not be added; continuing with the installation attempt..."
    
    # Install Docker
    apt update
    apt install -y docker-ce docker-ce-cli containerd.io
    
    # Start the service
    systemctl start docker
    systemctl enable docker
    
    # Verify that the installation succeeded
    if docker --version; then
        echo "------------------------------------------------------------"
        echo "Docker installation complete!"
    else
        whiptail --title "Error" --msgbox "Docker installation failed. Check the logs." 10 50
        exit 1
    fi
else
    echo "Docker is already installed; skipping installation."
fi

# Configure the Docker registry mirror
MIRROR_OPTIONS=(
    "1" "Xuanyuan Mirror (Recommended)"
    "2" "Tencent Cloud Mirror"
    "3" "USTC Mirror"
    "4" "NetEase 163 Mirror"
    "5" "Huawei Cloud Mirror"
    "6" "Alibaba Cloud Mirror"
    "7" "Custom Mirror"
    "8" "Skip Configuration"
)

MIRROR_CHOICE=$(whiptail --title "Select Docker Registry Mirror" --menu "Choose a Docker registry mirror to use" 20 60 10 \
"${MIRROR_OPTIONS[@]}" 3>&1 1>&2 2>&3) || {
    echo "Selection canceled; exiting."
    exit 1
}

case $MIRROR_CHOICE in
    1) MIRROR_URL="https://docker.xuanyuan.me" ;; 
    2) MIRROR_URL="https://mirror.ccs.tencentyun.com" ;; 
    3) MIRROR_URL="https://docker.mirrors.ustc.edu.cn" ;; 
    4) MIRROR_URL="https://hub-mirror.c.163.com" ;; 
    5) MIRROR_URL="https://05f073ad3c0010ea0f4bc00b7105ec20.mirror.swr.myhuaweicloud.com" ;; 
    6) MIRROR_URL="https://registry.aliyuncs.com" ;; 
    7) MIRROR_URL=$(whiptail --title "Custom Mirror" --inputbox "Enter the full mirror URL:" 10 60 3>&1 1>&2 2>&3) ;;
    8) MIRROR_URL="" ;; 
esac

if [ -n "$MIRROR_URL" ]; then
    mkdir -p /etc/docker
    if [ -f /etc/docker/daemon.json ]; then
        cp /etc/docker/daemon.json /etc/docker/daemon.json.bak
    fi
    cat > /etc/docker/daemon.json <<EOF
{
    "dns": ["8.8.8.8", "114.114.114.114"],
    "registry-mirrors": ["$MIRROR_URL"]
}
EOF
    whiptail --title "Configuration Successful" --msgbox "Added registry mirror: $MIRROR_URL\nPress Enter to restart Docker and continue..." 12 60
    echo "------------------------------------------------------------"
    echo "Restarting Docker..."
    systemctl restart docker.service
fi

# Create the installation directories
echo "------------------------------------------------------------"
echo "Creating installation directories..."
# Check for and create the data directory
if [ ! -d /opt/xiaozhi-server/data ]; then
    mkdir -p /opt/xiaozhi-server/data
    echo "Created data directory: /opt/xiaozhi-server/data"
else
    echo "Directory xiaozhi-server/data already exists; skipping creation."
fi

# Check for and create the model directory
if [ ! -d /opt/xiaozhi-server/models/SenseVoiceSmall ]; then
    mkdir -p /opt/xiaozhi-server/models/SenseVoiceSmall
    echo "Created model directory: /opt/xiaozhi-server/models/SenseVoiceSmall"
else
    echo "Directory xiaozhi-server/models/SenseVoiceSmall already exists; skipping creation."
fi

echo "------------------------------------------------------------"
echo "Downloading the speech recognition model..."
# Download the model file
MODEL_PATH="/opt/xiaozhi-server/models/SenseVoiceSmall/model.pt"
if [ ! -f "$MODEL_PATH" ]; then
    (
    for i in {1..20}; do
        echo $((i*5))
        sleep 0.5
    done
    ) | whiptail --title "Downloading" --gauge "Downloading the speech recognition model..." 10 60 0
    curl -fL --progress-bar https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt -o "$MODEL_PATH" || {
        whiptail --title "Error" --msgbox "Failed to download model.pt." 10 50
        exit 1
    }
else
    echo "model.pt already exists; skipping download."
fi

# Download the files only if an upgrade has not already completed
if [ -z "$UPGRADE_COMPLETED" ]; then
    check_and_download "/opt/xiaozhi-server/docker-compose_all.yml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml"
    check_and_download "/opt/xiaozhi-server/data/.config.yaml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml"
fi

# Start the Docker services
(
echo "------------------------------------------------------------"
echo "Pulling Docker images..."
echo "This may take a few minutes. Please wait."
docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d

if [ $? -ne 0 ]; then
    whiptail --title "Error" --msgbox "Failed to start the Docker services. Try a different registry mirror and run this script again." 10 60
    exit 1
fi

echo "------------------------------------------------------------"
echo "Checking service startup status..."
TIMEOUT=300
START_TIME=$(date +%s)
while true; do
    CURRENT_TIME=$(date +%s)
    if [ $((CURRENT_TIME - START_TIME)) -gt $TIMEOUT ]; then
        whiptail --title "Error" --msgbox "Service startup timed out. The expected log entry was not found within the allotted time." 10 60
        exit 1
    fi
    
    if docker logs xiaozhi-esp32-server-web 2>&1 | grep -q "Started AdminApplication in"; then
        break
    fi
    sleep 1
done

    echo "Server started successfully! Finishing configuration..."
    echo "Starting the services..."
    docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d
    echo "Services started."
)

# Configure the secret key

# Get the server's public IP address
PUBLIC_IP=$(hostname -I | awk '{print $1}')
whiptail --title "Configure Server Secret" --msgbox "Use a browser to open the control panel at one of the URLs below and register an account:\n\nInternal URL: http://127.0.0.1:8002/\nPublic URL: http://$PUBLIC_IP:8002/ (For cloud servers, allow ports 8000, 8001, and 8002 in the server security group.)\n\nThe first registered user becomes the super administrator; all subsequent users are regular users. Regular users can only bind devices and configure agents. The super administrator can manage models, users, and settings.\n\nAfter registering, press Enter to continue." 18 70
SECRET_KEY=$(whiptail --title "Configure Server Secret" --inputbox "Sign in to the control panel with the super administrator account.\nInternal URL: http://127.0.0.1:8002/\nPublic URL: http://$PUBLIC_IP:8002/\nIn the top menu, go to Parameter Dictionary → Parameter Management and find the parameter code: server.secret (server secret).\nCopy its value and enter it below.\n\nEnter the secret (leave blank to skip configuration):" 15 60 3>&1 1>&2 2>&3)

if [ -n "$SECRET_KEY" ]; then
    python3 -c "
import sys, yaml; 
config_path = '/opt/xiaozhi-server/data/.config.yaml'; 
with open(config_path, 'r') as f: 
    config = yaml.safe_load(f) or {}; 
config['manager-api'] = {'url': 'http://xiaozhi-esp32-server-web:8002/xiaozhi', 'secret': '$SECRET_KEY'}; 
with open(config_path, 'w') as f: 
    yaml.dump(config, f); 
"
    docker restart xiaozhi-esp32-server
fi

# Get and display the addresses
LOCAL_IP=$(hostname -I | awk '{print $1}')

# Hard-code the addresses because the WebSocket address cannot be obtained from the log file
whiptail --title "Installation Complete!" --msgbox "\
Server addresses:\n\
Management console: http://$LOCAL_IP:8002\n\
OTA: http://$LOCAL_IP:8002/xiaozhi/ota/\n\
Vision analysis API: http://$LOCAL_IP:8003/mcp/vision/explain\n\
WebSocket: ws://$LOCAL_IP:8000/xiaozhi/v1/\n\
\nInstallation complete! Thank you for using Xiaozhi.\nPress Enter to exit..." 16 70
