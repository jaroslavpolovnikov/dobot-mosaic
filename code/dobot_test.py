import socket
import time

ROBOT_IP = "192.168.1.6"

def send(port, cmd):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((ROBOT_IP, port))
        s.send((cmd + "\n").encode())
        resp = s.recv(1024).decode(errors="ignore")
        print(port, cmd, "=>", resp)
        return resp

# Dashboard port
send(29999, "EnableRobot()")
time.sleep(1)

send(29999, "ClearError()")
time.sleep(1)

# Motion port
send(30003, "MovJ(350,0,0,0,0,0)")
time.sleep(3)

send(30003, "MovJ(300,0,-50,0,0,0)")
time.sleep(3)

send(30003, "MovJ(350,0,0,0,0,0)")