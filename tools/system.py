import datetime
import psutil
import pyautogui

def current_time():
    return datetime.datetime.now().strftime("%I:%M %p")

def current_date():
    return datetime.datetime.now().strftime("%d %B %Y")

def current_day():
    return datetime.datetime.now().strftime("%A")

def system_condition():
    cpu = psutil.cpu_percent(interval=0.5)
    battery = psutil.sensors_battery()
    if battery is None:
        battery_text = "Battery information is unavailable."
    else:
        battery_text = f"battery is at {battery.percent:.0f}%"
    return f"CPU usage is {cpu:.0f}% and {battery_text}."

def volume_up():
    pyautogui.press("volumeup")
    return "Volume increased."

def volume_down():
    pyautogui.press("volumedown")
    return "Volume decreased."

def volume_mute():
    pyautogui.press("volumemute")
    return "Volume muted."
