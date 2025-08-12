import pyautogui
import time
import platform
import subprocess
import webbrowser

NOTEPAD_CONTENT = ""
ASSISTANT_BUSY = False

def open_notepad():
    system = platform.system()
    try:
        if system == 'Windows':
            subprocess.Popen(['notepad.exe'])
            time.sleep(1)  # wait for Notepad to open
            return True
        elif system == 'Darwin':
            subprocess.Popen(['open', '-a', 'TextEdit'])
            time.sleep(1)
            return True
        else:
            subprocess.Popen(['gedit'])
            time.sleep(1)
            return True
    except Exception as e:
        print(f"Open notepad error: {e}")
        return False

def write_to_notepad(text):
    # Sends keystrokes to the active window (should be Notepad)
    pyautogui.write(text, interval=0.03)  # type with slight delay between keys
    pyautogui.press('enter')

def process_command(text, current_lang, session_state):
    global NOTEPAD_CONTENT, ASSISTANT_BUSY
    
    text = text.lower().strip()
    
    # Language simplified to current_lang for brevity
    
    # Handle busy commands
    if ASSISTANT_BUSY:
        # Save file logic (same as before) ...
        # Write command example:
        if text.startswith('write') or text.startswith('எழுது'):
            # Extract what to write after 'write'
            to_write = text.replace('write', '').replace('எழுது', '').strip()
            if to_write:
                NOTEPAD_CONTENT += to_write + '\n'
                write_to_notepad(to_write)  # <- Send keystrokes to Notepad window
                return ("Added to Notepad." if current_lang == 'en' else "நோட்பேட்டில் சேர்க்கப்பட்டது."), current_lang, session_state
            else:
                return ("Please say what to write." if current_lang == 'en' else "என்ன எழுத வேண்டும் என்று சொல்லுங்கள்."), current_lang, session_state
        
        # Save as logic (same as before)...

        # Other busy commands...

    # Not busy commands (open notepad etc)
    if 'open notepad' in text or 'நோட்பேட்' in text:
        success = open_notepad()
        if success:
            ASSISTANT_BUSY = True
            NOTEPAD_CONTENT = ""
            return ("Opened notepad. You can start dictating code or text." if current_lang == 'en' else "நோட்பேட் திறக்கப்பட்டது. இப்போது எழுத தொடங்கலாம்."), current_lang, session_state
        else:
            return ("Failed to open Notepad." if current_lang == 'en' else "நோட்பேட் திற முடியவில்லை."), current_lang, session_state

    # Other commands...
    
    return ("Sorry, I didn't understand." if current_lang == 'en' else "மன்னிக்கவும், புரியவில்லை."), current_lang, session_state
