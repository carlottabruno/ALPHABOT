import socket
import RPi.GPIO as GPIO
from AlphaBot import AlphaBot

HOST = "0.0.0.0"
PORTA = 5000
BUFFER_SIZE = 1024

# Pin sensori IR ostacolo (valore 0 = ostacolo rilevato)
DR = 16
DL = 19

speed = 50
robot = AlphaBot(speed=speed)

GPIO.setmode(GPIO.BCM)
GPIO.setup(DR, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(DL, GPIO.IN, pull_up_down=GPIO.PUD_UP)


def ostacolo():
    return GPIO.input(DR) == 0 or GPIO.input(DL) == 0


s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind((HOST, PORTA))
s.listen(1)

print("Server AlphaBot attivo...")

connessione, indirizzo_client = s.accept()
print(f"Connesso a: {indirizzo_client}")

# Timeout breve: così il ciclo continua a controllare i sensori
# anche quando non arrivano comandi
connessione.settimeout(0.05)

movimento = None   
esci = False

try:
    while not esci:
        # --- Ricezione comandi ---
        try:
            dati = connessione.recv(BUFFER_SIZE)
            if not dati:
                break
            comando = dati.decode("utf-8")
        except socket.timeout:
            comando = ""

        for c in comando:
            print("Comando:", c)

            if c == 'w':
                if ostacolo():
                    robot.stop()
                    movimento = None
                    connessione.sendall(b'O')
                else:
                    robot.forward()
                    movimento = 'w'

            elif c == 's':
                robot.backward()
                movimento = 's'

            elif c == 'a':
                robot.left()
                movimento = 'a'

            elif c == 'd':
                robot.right()
                movimento = 'd'

            elif c == 'e':
                speed = min(100, speed + 10)
                robot.increase_speed(speed)
                print(f"Nuova velocità: {speed}")

            elif c == 'r':
                speed = max(0, speed - 10)
                robot.decrease_speed(speed)
                print(f"Nuova velocità: {speed}")

            elif c == 'x':
                robot.stop()
                movimento = None

            elif c == 'q':
                print("Chiusura...")
                esci = True
                break

        # --- Controllo sensori: stop automatico se vado avanti ---
        if movimento == 'w' and ostacolo():
            robot.stop()
            movimento = None
            print("Ostacolo! Stop automatico")
            try:
                connessione.sendall(b'O')
            except OSError:
                pass

finally:
    robot.stop()
    robot.cleanup()
    GPIO.cleanup()
    connessione.close()
    s.close()
    print("Server chiuso.")