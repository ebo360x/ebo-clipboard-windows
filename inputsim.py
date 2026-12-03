import time
import pyperclip
import keyboard



def set_clipboard(text):
    pyperclip.copy(text)


def paste():
    keyboard.send("ctrl+v")


def paste_text(text):
    set_clipboard(text)
    time.sleep(0.05)
    paste()


def simulate_backspace():
    keyboard.send("backspace")


def simulate_numpad_enter():
    keyboard.send("enter")


def simulate_tab():
    keyboard.send("tab")