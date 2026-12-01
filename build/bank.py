#
# A bank (server) in Python - CSCI 368
# Adapted from Ivan Velichko's TCP Sockets Tutorial
# Any/all of this code can be 

import sys
import socket
import argparse
import cryptography.fernet
from moneyed import Money, USD
import json
from os import _exit as quit
import os
from cryptography.fernet import Fernet

def main():
    parser = argparse.ArgumentParser(exit_on_error=False)
    parser.add_argument("-s", help="auth file", type=str, default="bank.auth")
    parser.add_argument("-p", help="port number", type=int, default=3000)

    try:
        args = parser.parse_args()
    except argparse.ArgumentError:
        sys.exit(255)

    # dictionary of accounts: [balance, cardfile value]
    bankdata = {}

    # create auth file
    if os.path.isfile(args.s):
        sys.exit(255) # file shouldn't already exist
    
    authkey = Fernet.generate_key()
    f = Fernet(authkey)
    with open(args.s, "wb") as file:
        file.write(authkey)
    print("created")

    # Set up socket
    serv_sock = socket.socket(
        socket.AF_INET,      # IPv4 Internet socket
        socket.SOCK_STREAM,  # stream-oriented socket
        proto=0              # choose the default protocol: TCP for AF_INET + SOCK_STREAM
    )

    # Bind to socket and start listening
    serv_sock.bind(('127.0.0.1', args.p))
    serv_sock.listen(10) # argument determines max number of queued connections

    # Main loop: accept a connection, receive, send
    while True:
        # accept a new connection from the backlog queue
        client_sock, client_addr = serv_sock.accept()
        client_sock.settimeout(10.0)
        #print(f"client address: {client_addr}")

        recieved, failed = recieve_message(client_sock, f)
        
        if failed:
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
        else:
            mode = recieved[0]
            if mode == "n":
                account = recieved[1:].split(",")[0]
                amount = float(recieved[1:].split(",")[1])

                if account in bankdata:
                    # account shouldn't already exist
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                else:
                    # generate random string for card file
                    card = os.urandom(16).hex()
                    bankdata[account] = [Money(amount, USD), card]

                    message = f.encrypt(card.encode())
                    send_message(client_sock, message)

                    output = {"account": account, "initial_balance": float(amount)}
                    print(json.dumps(output))

            elif mode == "d":
                account = recieved[1:].split(",")[0]
                amount = float(recieved[1:].split(",")[1])
                card = recieved[1:].split(",")[2]

                if account not in bankdata:
                    # account must exist
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                elif card != bankdata[account][1]:
                    # card must be valid
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                else:
                    bankdata[account][0] += Money(amount, USD)

                    message = f.encrypt("c".encode())
                    send_message(client_sock, message)

                    output = {"account": account, "deposit": float(amount)}
                    print(json.dumps(output))

            elif mode == "w":
                account = recieved[1:].split(",")[0]
                amount = float(recieved[1:].split(",")[1])
                card = recieved[1:].split(",")[2]

                if account not in bankdata:
                    # account must exist
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                elif card != bankdata[account][1]:
                    # card must be valid
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                elif (bankdata[account][0] - Money(amount, USD)) < Money(0, USD):
                    # can't withdraw more than you have
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                else:
                    bankdata[account][0] -= Money(amount, USD)

                    message = f.encrypt("c".encode())
                    send_message(client_sock, message)

                    output = {"account": account, "withdraw": float(amount)}
                    print(json.dumps(output))

            elif mode == "g":
                account = recieved[1:].split(",")[0]
                card = recieved[1:].split(",")[1]

                if account not in bankdata:
                    # account must exist
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                elif card != bankdata[account][1]:
                    # card must be valid
                    message = f.encrypt("e".encode())
                    send_message(client_sock, message)
                else:
                    balance = bankdata[account][0].amount

                    message = f.encrypt(str(balance).encode())
                    send_message(client_sock, message)

                    output = {"account": account, "balance": float(balance)}
                    print(json.dumps(output))

def send_message(client_sock, message):
    try:    
        client_sock.sendall(message)
        client_sock.close()
    except:
        print("protocol error")

def recieve_message(client_sock, f):
    try:
        chunks = []
        while(True):
            data = client_sock.recv(2048)
            if not data:
                break
            chunks.append(data)
    except:
        print("protocol error")
        return None, True

    try:
        recieved = f.decrypt(b''.join(chunks)).decode()
        return recieved, False
    except cryptography.fernet.InvalidToken:
        # wrong auth
        return None, True

if __name__ == "__main__":
    main()
