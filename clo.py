import argparse
import shutil
import time
from datetime import datetime
from math import ceil

import chime
import pyfiglet
from rich.align import Align
from rich.live import Live
from rich.text import Text


def mostrar_grande(tiempo):
    hora = pyfiglet.figlet_format(tiempo, font="doh", width=200)
    hora_stripeada = hora.rstrip()
    alto = shutil.get_terminal_size().lines
    deformado = hora_stripeada.split("\n")
    caja_buenas = []
    for linea in deformado:
        if linea.strip():
            caja_buenas.append(linea)
    final = "\n".join(caja_buenas)
    return Align.center(Text(final), vertical="middle", height=alto)


def reloj():
    hora = datetime.now().strftime("%H:%M:%S")
    try:
        with Live(mostrar_grande(hora), screen=True) as live:
            while True:
                hora = datetime.now().strftime("%H:%M:%S")
                live.update(mostrar_grande(hora))
                time.sleep(1)
    except KeyboardInterrupt:
        pass


def temporizador(tiempo, live):
    fin = time.monotonic() + tiempo * 60
    while fin - time.monotonic() > 0:
        restantes = ceil(fin - time.monotonic())
        minutos, segundos = divmod(restantes, 60)
        texto = f"{minutos:02d}:{segundos:02d}"
        live.update(mostrar_grande(texto))
        time.sleep(1)
    live.update(mostrar_grande("00:00"))
    chime.success(sync=True)


def pomodoro():
    try:
        with Live(screen=True) as live:
            ronda = 0
            while True:
                ronda += 1
                temporizador(25, live)
                if ronda % 4 == 0:
                    temporizador(15, live)
                else:
                    temporizador(5, live)
    except KeyboardInterrupt:
        pass


def main():
    parser = argparse.ArgumentParser(
        description="Control the time from the terminal",
        prog="clo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
             ██████╗██╗      ██████╗ 
            ██╔════╝██║     ██╔═══██╗
            ██║     ██║     ██║   ██║
            ██║     ██║     ██║   ██║
            ╚██████╗███████╗╚██████╔╝
             ╚═════╝╚══════╝ ╚═════╝
            """,
    )
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("-p", "--pomodoro", action="store_true")
    grupo.add_argument("-t", "--timer", type=int, metavar="MIN")
    args = parser.parse_args()
    if args.pomodoro:
        pomodoro()
    elif args.timer is not None:
        try:
            with Live(screen=True) as live:
                temporizador(args.timer, live)
            hora = datetime.now().strftime("%H:%M:%S")
            print(f"Ended at {hora}")
        except KeyboardInterrupt:
            pass
    else:
        reloj()


if __name__ == "__main__":
    main()
