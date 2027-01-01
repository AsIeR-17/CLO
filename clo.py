import argparse
import os
import re
import shutil
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from functools import lru_cache
from math import ceil

import chime
import pyfiglet
from rich.align import Align
from rich.console import Group
from rich.live import Live
from rich.text import Text

if sys.platform == "win32":
    import msvcrt
else:
    import select
    import termios
    import tty

TRABAJO = r"""
  _\|/_
 /     \
|       |
 \_____/
"""

DESCANSO = r"""
   ( (
  .----.
  |    |]
  '----'
"""

DESCANSO_LARGO = r"""
|      z Z
|         z
|(o)_______
|__________|
"""


@contextmanager
def teclado():
    if sys.platform == "win32":

        def leer():
            return msvcrt.getwch().lower() if msvcrt.kbhit() else None

        yield leer
    else:
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)

            def leer():
                if select.select([fd], [], [], 0)[0]:
                    return os.read(fd, 1).decode(errors="ignore").lower()
                return None

            yield leer
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, original)


@lru_cache
def cargar_fuente(fuente):
    return pyfiglet.Figlet(font=fuente, width=200)


def mostrar_grande(tiempo, fuente, etiqueta="", accion=""):
    hora = cargar_fuente(fuente).renderText(tiempo)
    hora_stripeada = hora.rstrip()
    alto = shutil.get_terminal_size().lines
    deformado = hora_stripeada.split("\n")
    caja_buenas = []
    for linea in deformado:
        if linea.strip():
            caja_buenas.append(linea)
    final = "\n".join(caja_buenas)
    esquina = Text(etiqueta, justify="right")
    dibujo = Align.left(Text(accion.strip("\n")))
    reloj_grande = Align.center(Text(final), vertical="middle", height=alto - 5)
    return Group(esquina, reloj_grande, dibujo)


def reloj():
    hora = datetime.now().strftime("%H:%M:%S")
    try:
        with Live(mostrar_grande(hora, "doh"), screen=True) as live:
            while True:
                hora = datetime.now().strftime("%H:%M:%S")
                live.update(mostrar_grande(hora, "doh"))
                time.sleep(1)
    except KeyboardInterrupt:
        pass


def temporizador(tiempo, live, etiqueta="", accion=""):
    fin = time.monotonic() + tiempo
    while fin - time.monotonic() > 0:
        restantes = ceil(fin - time.monotonic())
        horas, resto = divmod(restantes, 3600)
        minutos, segundos = divmod(resto, 60)
        if horas:
            texto = f"{horas}:{minutos:02d}:{segundos:02d}"
        else:
            texto = f"{minutos:02d}:{segundos:02d}"
        live.update(mostrar_grande(texto, "doh", etiqueta, accion))
        time.sleep(1)
    live.update(mostrar_grande("00:00", "doh", etiqueta, accion))
    chime.success(sync=True)


def formateador_hora(tiempo):
    if tiempo.isdigit():
        total = int(tiempo) * 60
    else:
        coincidencia = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", tiempo)
        if not coincidencia:
            raise argparse.ArgumentTypeError(f"Invalid format: {tiempo}")
        h, m, s = (int(g or 0) for g in coincidencia.groups())
        total = h * 3600 + m * 60 + s

    if total == 0:
        raise argparse.ArgumentTypeError("Time must be greater than 0")
    return total


def crono():
    acumulado = 0.0
    inicio = time.perf_counter()
    corriendo = True
    texto = "00:00.000"

    try:
        with teclado() as leer_tecla, Live(screen=True) as live:
            while True:
                total = acumulado
                if corriendo:
                    total += time.perf_counter() - inicio

                segundos, ms = divmod(int(total * 1000), 1000)
                minutos, segundos = divmod(segundos, 60)
                texto = f"{minutos:02}:{segundos:02}.{ms:03}"
                live.update(mostrar_grande(texto, "mono12"), refresh=True)

                tecla = leer_tecla()
                if tecla == " ":
                    if corriendo:
                        acumulado += time.perf_counter() - inicio
                    else:
                        inicio = time.perf_counter()
                    corriendo = not corriendo
                elif tecla == "r":
                    acumulado = 0.0
                    corriendo = False

                time.sleep(0.01)
    except KeyboardInterrupt:
        pass

    print(f"Tiempo: {texto}")


def pomodoro(trabajo, descanso, descanso_largo):
    try:
        with Live(screen=True) as live:
            ronda = 0
            while True:
                ronda += 1
                numero = (ronda - 1) % 4 + 1
                temporizador(trabajo * 60, live, f"  {numero}/4", TRABAJO)
                if ronda % 4 == 0:
                    temporizador(descanso_largo * 60, live, "", DESCANSO_LARGO)
                else:
                    temporizador(descanso * 60, live, "", DESCANSO)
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
    grupo.add_argument(
        "-t",
        "--timer",
        type=formateador_hora,
        metavar="MIN",
        help="Start a timer with x minutes",
    )
    grupo.add_argument(
        "-s", "--stopwatch", action="store_true", help="Start a stopwatch"
    )
    grupo.add_argument("-p", "--pomodoro", action="store_true")
    parser.add_argument(
        "--work", type=int, default=25, metavar="MIN", help="Minutes of work"
    )
    parser.add_argument(
        "--rest", type=int, default=5, metavar="MIN", help="Minutes of rest"
    )
    parser.add_argument(
        "--long-rest",
        type=int,
        default=15,
        metavar="MIN",
        help="Minutes of the long rest",
    )
    args = parser.parse_args()
    if args.pomodoro:
        pomodoro(args.work, args.rest, args.long_rest)
    elif args.stopwatch:
        crono()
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
