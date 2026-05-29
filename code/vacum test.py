import socket
import time

ROBOT_IP = "192.168.1.6"

dash = socket.socket()
dash.connect((ROBOT_IP, 29999))


def cmd(c):
    print(f"\nSEND: {c}")

    dash.send((c + "\n").encode())

    try:
        resp = dash.recv(1024).decode(errors="ignore")
        print("RESP:", resp)
    except:
        print("NO RESPONSE")


# ----------------------------------------
# enable
# ----------------------------------------

cmd("ClearError()")
cmd("EnableRobot()")

time.sleep(1)

# ----------------------------------------

# ----------------------------------------
# TEST 2
# DO(2,ON)
# ----------------------------------------

print("\n=== TEST 2 ===")

cmd("DO(2,ON)")
time.sleep(2)

cmd("DO(2,OFF)")
time.sleep(1)

# ----------------------------------------
# TEST 3
# DOExecute
# ----------------------------------------

print("\n=== TEST 3 ===")

cmd("DOExecute(2,1)")
time.sleep(2)

cmd("DOExecute(2,0)")
time.sleep(1)

# ----------------------------------------
# TEST 4
# ToolDO
# ----------------------------------------

print("\n=== TEST 4 ===")

cmd("ToolDO(2,1)")
time.sleep(2)

cmd("ToolDO(2,0)")
time.sleep(1)

# ----------------------------------------
# TEST 5
# ToolDOExecute
# ----------------------------------------

print("\n=== TEST 5 ===")

cmd("ToolDOExecute(2,1)")
time.sleep(2)

cmd("ToolDOExecute(2,0)")
time.sleep(1)

# ----------------------------------------
# TEST BLOW
# ----------------------------------------

print("\n=== TEST BLOW ===")

cmd("DO(1,1)")
time.sleep(0.5)

cmd("DO(1,0)")

dash.close()