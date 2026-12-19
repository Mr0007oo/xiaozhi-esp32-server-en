# Automatic Updates for Full-Module Source Deployments

This guide helps full-module source deployment users automate upgrades by pulling source code, building the modules, and restarting their services.

The project's test platform, `https://2662r3426b.vicp.fun`, has used this method since launch with good results.

See the video tutorial by Bilibili creator `Bile Labs`: [A complete guide to automatically updating the open-source Xiaozhi server and configuring the latest MCP endpoint](https://www.bilibili.com/video/BV15H37zHE7Q).

# Prerequisites
- Your computer/server runs Linux.
- You have successfully completed the entire deployment process.
- You want to keep up with the latest features but would prefer to automate updates instead of deploying manually each time.

The second prerequisite is mandatory. Some files and environments used in this guide, such as JDK, Node.js, and Conda, are created during the full deployment process. Without completing that process, some of the files referenced below may be unfamiliar.

# What This Guide Automates
- Work around issues pulling the latest source code from within China.
- Pull code and build the frontend automatically.
- Pull code, build the Java application, stop the process using port 8002, and restart the service on port 8002.
- Pull Python code, stop the process using port 8000, and restart the service on port 8000.

# Step 1: Choose a Project Directory

For example, I use the following newly created, empty directory. You can use the same path to avoid errors:
```
/home/system/xiaozhi
```

# Step 2: Clone This Project
First, run the following command to download the source code. It works on computers and servers in China without requiring a VPN:

```
cd /home/system/xiaozhi
git clone https://ghproxy.net/https://github.com/Mr0007oo/xiaozhi-esp32-server-en.git
```

After running the command, a `xiaozhi-esp32-server` directory containing the project source will appear in your project directory.

# Step 3: Copy the Required Files

If you have completed the deployment process, you should be familiar with the FunASR model file `xiaozhi-server/models/SenseVoiceSmall/model.pt` and your private configuration file `xiaozhi-server/data/.config.yaml`.

Copy `model.pt` to the new directory as follows:
```
# Create the required directory
mkdir -p /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/

cp /path/to/your/original/.config.yaml /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/.config.yaml
cp /path/to/your/original/model.pt /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/models/SenseVoiceSmall/model.pt
```

# Step 4: Create Three Automated Build Scripts

## 4.1 Automatically Build the `manager-web` Module
In `/home/system/xiaozhi/`, create a file named `update_8001.sh` with the following contents:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git fetch --all
git reset --hard
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web
npm install
npm run build
rm -rf /home/system/xiaozhi/manager-web
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web/dist /home/system/xiaozhi/manager-web
```

Save the file, then make it executable:
```
chmod 777 update_8001.sh
```
Continue to the next step.

## 4.2 Automatically Build and Run the `manager-api` Module
In `/home/system/xiaozhi/`, create a file named `update_8002.sh` with the following contents:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api
rm -rf target
mvn clean package -Dmaven.test.skip=true
cd /home/system/xiaozhi/

# Find the process ID using port 8002
PID=$(sudo netstat -tulnp | grep 8002 | awk '{print $7}' | cut -d'/' -f1)

rm -rf /home/system/xiaozhi/xiaozhi-esp32-api.jar
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api/target/xiaozhi-esp32-api.jar /home/system/xiaozhi/xiaozhi-esp32-api.jar

# Check whether a process ID was found
if [ -z "$PID" ]; then
  echo "No process found using port 8002"
else
  echo "Found a process using port 8002, PID: $PID"
  # Kill the process
  kill -9 $PID
  kill -9 $PID
  echo "Killed process $PID"
fi

nohup java -jar xiaozhi-esp32-api.jar --spring.profiles.active=dev &

tail -f nohup.out
```

Save the file, then make it executable:
```
chmod 777 update_8002.sh
```
Continue to the next step.

## 4.3 Automatically Build and Run the Python Project
In `/home/system/xiaozhi/`, create a file named `update_8000.sh` with the following contents:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main

# Find the process ID using port 8000
PID=$(sudo netstat -tulnp | grep 8000 | awk '{print $7}' | cut -d'/' -f1)

# Check whether a process ID was found
if [ -z "$PID" ]; then
  echo "No process found using port 8000"
else
  echo "Found a process using port 8000, PID: $PID"
  # Kill the process
  kill -9 $PID
  kill -9 $PID
  echo "Killed process $PID"
fi
cd main/xiaozhi-server
# Initialize the conda environment
source ~/.bashrc
conda activate xiaozhi-esp32-server
pip install -r requirements.txt
nohup python app.py >/dev/null &
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

Save the file, then make it executable:
```
chmod 777 update_8000.sh
```
Continue to the next step.

# Routine Updates

After creating all the scripts above, run these commands in order to automatically update and start the services:

```
cd /home/system/xiaozhi
# Update and start the Java application
./update_8001.sh
# Update the web application
./update_8002.sh
# Update and start the Python application
./update_8000.sh


# To view Java logs later, run:
tail -f nohup.out
# To view Python logs later, run:
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

# Notes
The test platform `https://2662r3426b.vicp.fun` uses Nginx as a reverse proxy. See [this issue](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/issues/791) for the `nginx.conf` configuration.

## FAQ

### 1. Why can't I see port 8001?
Port 8001 is used to run the frontend in a development environment. For server deployments, it is not recommended to run the frontend on port 8001 with `npm run serve`. Instead, build it into HTML files as shown in this guide and use Nginx to manage access.

### 2. Do I need to manually apply SQL statements with each update?
No. The project uses **Liquibase** to manage database versions and automatically runs new SQL scripts.