#
# An ATM (client) in Python - CSCI 368
#
#

import sys
import argparse     # https://docs.python.org/3/library/argparse.html
import socket       # https://docs.python.org/3/library/socket.html
from os import _exit as quit
import os
from moneyed import Money, USD
import json
import cryptography.fernet
from cryptography.fernet import Fernet

def main():
    # Parse arguments
    parser = argparse.ArgumentParser(exit_on_error=False)
    parser.add_argument("-s", help="auth file", type=str, default="bank.auth")
    parser.add_argument("-i", help="ip address", type=str, default="127.0.0.1")
    parser.add_argument("-p", help="port number", type=int, default=3000)
    parser.add_argument("-c", help="card file", type=str, default=None)
    parser.add_argument("-a", help="account name (required)", type=str, required=True)

    # mode of operation
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("-n", help="new account", type=float)
    modes.add_argument("-d", help="deposit", type=float)
    modes.add_argument("-w", help="withdrawl", type=float)
    modes.add_argument("-g", help="get balance", action="store_true")

    try:
        args = parser.parse_args()
    except argparse.ArgumentError:
        sys.exit(255)

    # default card file name
    if args.c == None:
        args.c = args.a + ".card"

    # auth file
    if not os.path.isfile(args.s):
        # auth file doesn't exist
        sys.exit(255)
    with open(args.s, "r") as file:
        authkey = file.readline()
        try:
            f = Fernet(authkey)
        except:
            sys.exit(255)
    
    # Create a client TCP socket
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_sock.settimeout(10.0)

    # Connect to the server
    try:
        client_sock.connect((args.i, args.p))
    except:
        sys.exit(63)


    # Send/receive some data
    # TODO: do something more interesting than send 'Hello world!'!
    # Note that Python's send and recv methods expect bytes! check out encode + decode methods
    value = None
    if args.n is not None:
        # -n action
        value = Money(args.n, USD)

        if os.path.isfile(args.c): # card file can't already exist
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)
        if value < Money(10.00, USD): # check balance
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)

        message = f.encrypt(("n" + args.a + "," + str(args.n)).encode())
        send_message(client_sock, message)
        recieved = recieve_message(client_sock, f)

        if recieved != "e":
            # make card file after succesful communication
            with open(args.c, "w") as f:
                f.write(recieved)

            output = {"account": args.a, "initial_balance": float(value.amount)}
            print(json.dumps(output))
        else:
            sys.exit(255)

    elif args.d is not None:
        # -d action
        value = Money(args.d, USD)

        if value <= Money(0.00, USD): # can't deposit negative amounts
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)
        if not os.path.isfile(args.c): # check if the card file exists
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)

        if not os.path.isfile(args.c): # card file must exist
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)

        with open(args.c) as cardfile:
            card = cardfile.readline()

        message = f.encrypt(("d" + args.a + "," + str(args.d) + "," + card).encode())
        send_message(client_sock, message)
        recieved = recieve_message(client_sock, f)

        if recieved == "c":
            output = {"account": args.a, "deposit": float(value.amount)}
            print(json.dumps(output))
        else:
            sys.exit(255)

    elif args.w is not None:
        # -w action
        value = Money(args.w, USD)

        if value <= Money(0.00, USD): # can't withdraw negative amounts
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)
        if not os.path.isfile(args.c): # card file must exist
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)

        with open(args.c) as cardfile:
            card = cardfile.readline()

        message = f.encrypt(("w" + args.a + "," + str(args.w) + "," + card).encode())
        send_message(client_sock, message)
        recieved = recieve_message(client_sock, f)

        if recieved == "c":
            output = {"account": args.a, "withdraw": float(value.amount)}
            print(json.dumps(output))
        else:
            sys.exit(255)

    elif args.g == True:
        # -g action
        if not os.path.isfile(args.c): # card file must exist
            message = f.encrypt("e".encode())
            send_message(client_sock, message)
            sys.exit(255)
        
        with open(args.c) as cardfile:
            card = cardfile.readline()
        
        message = f.encrypt(("g" + args.a + "," + card).encode())
        send_message(client_sock, message)
        recieved = recieve_message(client_sock, f)

        # check if bank errored
        if recieved[0] == "e":
            sys.exit(255)
        
        output = {"account": args.a, "balance": float(recieved)}
        print(json.dumps(output))    

    # Disconnect from the server:
    client_sock.close()

def send_message(client_sock, message):
    try:
        client_sock.sendall(message)
        client_sock.shutdown(socket.SHUT_WR)
    except:
        sys.exit(63)

def recieve_message(client_sock, f):
    try:
        chunks = []
        while True:
            data = client_sock.recv(2048)
            if not data:
                break
            chunks.append(data)
    except:
        sys.exit(63)

    try:
        recieved = (f.decrypt(b''.join(chunks))).decode()
    except cryptography.fernet.InvalidToken:
        # wrong auth
        sys.exit(255)

    return recieved

if __name__ == "__main__":
    main()
