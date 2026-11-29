import datetime
import psutil
import pyautogui

VOLUME_STEPS = 5      # each key press is about 2 %, so 5 presses = about 10 %

def current_time():
    return datetime.datetime.now().strftime("%I:%M %p").lstrip("0")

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
        state = ""
        if battery.power_plugged is True:
            state = " and charging"
        elif battery.power_plugged is False:
            state = " and not charging"
        battery_text = f"battery is at {battery.percent:.0f}%{state}"
    return f"CPU usage is {cpu:.0f}% and {battery_text}."

def volume_up():
    pyautogui.press("volumeup", presses=VOLUME_STEPS, interval=0.02)
    return "Volume increased."

def volume_down():
    pyautogui.press("volumedown", presses=VOLUME_STEPS, interval=0.02)
    return "Volume decreased."

def volume_mute():
    # Windows only offers a mute TOGGLE key, so a second call un-mutes.
    pyautogui.press("volumemute")
    return "Volume mute toggled."
