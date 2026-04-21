import customtkinter as ctk
import speech_recognition as sr
import pygame
import threading
import os
import uuid
import time
import re
import subprocess
import json
import math
import tkinter as tk
import string
import random
import webbrowser
from datetime import datetime, timedelta
from openai import OpenAI
from tavily import TavilyClient
from difflib import get_close_matches

# ============================================================
#  CONFIGURATION - PASTE YOUR API KEYS HERE
#  Get free keys:
#  • OpenRouter: https://openrouter.ai/keys (use free models!)
#  • Tavily: https://app.tavily.com (1000 free searches/month)
# ============================================================
OPENROUTER_API_KEY = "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"  # <<< PASTE YOUR OPENROUTER API KEY HERE
TAVILY_API_KEY     = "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"  # <<< PASTE YOUR TAVILY API KEY HERE

WAKE_WORD      = "hello"
ASSISTANT_NAME = "Jarvis"

# WORKING MODELS (choose one - uncomment your choice)
MODEL = "openai/gpt-3.5-turbo"                    # Fastest, reliable
# MODEL = "openai/gpt-4-turbo"                    # Smarter, slower
# MODEL = "meta-llama/llama-3-70b-instruct"       # Free tier available
# MODEL = "anthropic/claude-3-haiku"              # Fast Claude
# MODEL = "google/gemini-1.5-flash"               # Google's model

# Memory file path
MEMORY_FILE = "jarvis_memory.json"
REMINDERS_FILE = "jarvis_reminders.json"

# ============================================================
#  SMART FEATURES - Quick Actions & Utilities
#  Handles calculations, conversions, system commands, web actions
# ============================================================
class SmartActions:
    """Handles quick actions like calculations, conversions, system commands"""
    
    @classmethod
    def process(cls, text: str) -> str | None:
        """Process smart action commands and return response if handled"""
        text_lower = text.lower()
        
        # ================================================
        #  CALCULATOR - Mathematical expressions
        # ================================================
        calc_patterns = [
            r'calculate\s+(.+)',
            r'what is\s+(.+)',
            r'what\'s\s+(.+)',
            r'compute\s+(.+)',
            r'(\d+[\+\-\*\/]\d+)',
            r'kitna hua\s+(.+)',
            r'calculate karo\s+(.+)',
            r'ginti karo\s+(.+)',
            r'hisab karo\s+(.+)',
            r'jod\s+(.+)',
            r'ghata\s+(.+)',
            r'guna\s+(.+)',
            r'bhag\s+(.+)',
        ]
        
        for pattern in calc_patterns:
            match = re.search(pattern, text_lower)
            if match:
                expr = match.group(1).strip()
                # Clean expression - replace word operators with symbols
                expr = expr.replace('x', '*').replace('×', '*').replace('÷', '/')
                expr = expr.replace('plus', '+').replace('minus', '-')
                expr = expr.replace('times', '*').replace('divided by', '/')
                expr = expr.replace('into', '*').replace('by', '/')
                expr = expr.replace('jod', '+').replace('ghata', '-')
                expr = expr.replace('guna', '*').replace('bhag', '/')
                expr = re.sub(r'[^0-9\+\-\*\/\.\s\(\)]', '', expr)
                
                if expr and re.search(r'[\+\-\*\/]', expr):
                    try:
                        result = eval(expr)
                        if isinstance(result, float):
                            result = round(result, 4)
                        # Format large numbers with commas
                        if result > 1000:
                            formatted = f"{result:,.2f}" if isinstance(result, float) else f"{result:,}"
                            return f"Calculation result: {formatted}"
                        return f"Calculation result: {result}"
                    except:
                        pass
                break
        
        # ================================================
        #  TIME AND DATE
        # ================================================
        if any(word in text_lower for word in ['time', 'samay', 'kitne baje', 'what time', 'current time', 'abhi kitne baje hain', 'time batao', 'samay batao']):
            now = datetime.now()
            hour = now.strftime('%I')
            minute = now.strftime('%M')
            ampm = now.strftime('%p')
            day = now.strftime('%A')
            month = now.strftime('%B')
            date = now.strftime('%d')
            year = now.strftime('%Y')
            
            # Hindi day names
            hindi_days = {
                'Monday': 'सोमवार', 'Tuesday': 'मंगलवार', 'Wednesday': 'बुधवार',
                'Thursday': 'गुरुवार', 'Friday': 'शुक्रवार', 'Saturday': 'शनिवार', 'Sunday': 'रविवार'
            }
            hindi_months = {
                'January': 'जनवरी', 'February': 'फरवरी', 'March': 'मार्च', 'April': 'अप्रैल',
                'May': 'मई', 'June': 'जून', 'July': 'जुलाई', 'August': 'अगस्त',
                'September': 'सितंबर', 'October': 'अक्टूबर', 'November': 'नवंबर', 'December': 'दिसंबर'
            }
            
            # Check if Hindi response needed
            if any(hindi in text for hindi in ['समय', 'बजे', 'टाइम', 'samay', 'batao']):
                hindi_day = hindi_days.get(day, day)
                hindi_month = hindi_months.get(month, month)
                return f"अभी {hour}:{minute} {ampm} बजे हैं। आज {hindi_day}, {date} {hindi_month} {year} है।"
            return f"It's {hour}:{minute} {ampm} on {day}, {month} {date}, {year}."
        
        if any(word in text_lower for word in ['date', 'tarikh', 'aaj ki date', 'what day', 'aaj ka din', 'aaj kya tarikh hai', 'date batao']):
            now = datetime.now()
            if any(hindi in text for hindi in ['तारीख', 'दिन', 'आज', 'tarikh']):
                hindi_days = {'Monday': 'सोमवार', 'Tuesday': 'मंगलवार', 'Wednesday': 'बुधवार',
                              'Thursday': 'गुरुवार', 'Friday': 'शुक्रवार', 'Saturday': 'शनिवार', 'Sunday': 'रविवार'}
                hindi_months = {'January': 'जनवरी', 'February': 'फरवरी', 'March': 'मार्च', 'April': 'अप्रैल',
                                'May': 'मई', 'June': 'जून', 'July': 'जुलाई', 'August': 'अगस्त',
                                'September': 'सितंबर', 'October': 'अक्टूबर', 'November': 'नवंबर', 'December': 'दिसंबर'}
                return f"आज {hindi_days.get(now.strftime('%A'), now.strftime('%A'))}, {now.strftime('%d')} {hindi_months.get(now.strftime('%B'), now.strftime('%B'))} {now.strftime('%Y')} है।"
            return f"Today is {now.strftime('%A')}, {now.strftime('%B')} {now.strftime('%d')}, {now.strftime('%Y')}."
        
        # ================================================
        #  DAY OF WEEK
        # ================================================
        if any(word in text_lower for word in ['what day is today', 'aaj kaun sa din hai', 'aaj kya din hai']):
            now = datetime.now()
            hindi_days = {'Monday': 'सोमवार', 'Tuesday': 'मंगलवार', 'Wednesday': 'बुधवार',
                          'Thursday': 'गुरुवार', 'Friday': 'शुक्रवार', 'Saturday': 'शनिवार', 'Sunday': 'रविवार'}
            day = now.strftime('%A')
            if any(hindi in text for hindi in ['दिन', 'din']):
                return f"आज {hindi_days.get(day, day)} है।"
            return f"Today is {day}."
        
        # ================================================
        #  SYSTEM CONTROLS - Volume (Simulated)
        # ================================================
        if 'volume up' in text_lower or 'increase volume' in text_lower or 'awaz badhao' in text_lower or 'volume badhao' in text_lower or 'sound badhao' in text_lower:
            return "🔊 Increasing volume. (Simulated - would work with system integration)"
        
        if 'volume down' in text_lower or 'decrease volume' in text_lower or 'awaz kam karo' in text_lower or 'volume kam karo' in text_lower or 'sound kam karo' in text_lower:
            return "🔉 Decreasing volume. (Simulated - would work with system integration)"
        
        if 'mute' in text_lower or 'silent' in text_lower or 'chup' in text_lower or 'mute karo' in text_lower:
            return "🔇 Muted. (Simulated - would work with system integration)"
        
        if 'unmute' in text_lower or 'sound on' in text_lower or 'unmute karo' in text_lower:
            return "🔊 Unmuted. (Simulated - would work with system integration)"
        
        if 'volume set' in text_lower or 'set volume' in text_lower:
            match = re.search(r'(?:volume|set)\s+(?:to\s+)?(\d+)', text_lower)
            if match:
                level = match.group(1)
                return f"🔊 Volume set to {level}%. (Simulated)"
        
        # ================================================
        #  BRIGHTNESS CONTROL (Simulated)
        # ================================================
        if 'brightness up' in text_lower or 'increase brightness' in text_lower or 'brightness badhao' in text_lower or 'rojni badhao' in text_lower or 'chamak badhao' in text_lower:
            return "☀️ Increasing brightness. (Simulated - would work with system integration)"
        
        if 'brightness down' in text_lower or 'decrease brightness' in text_lower or 'brightness kam karo' in text_lower or 'rojni kam karo' in text_lower or 'chamak kam karo' in text_lower:
            return "🌙 Decreasing brightness. (Simulated - would work with system integration)"
        
        # ================================================
        #  OPEN WEBSITES
        # ================================================
        sites = {
            'youtube': 'https://youtube.com',
            'google': 'https://google.com',
            'gmail': 'https://gmail.com',
            'github': 'https://github.com',
            'facebook': 'https://facebook.com',
            'instagram': 'https://instagram.com',
            'twitter': 'https://twitter.com',
            'linkedin': 'https://linkedin.com',
            'whatsapp': 'https://web.whatsapp.com',
            'amazon': 'https://amazon.in',
            'flipkart': 'https://flipkart.com',
            'netflix': 'https://netflix.com',
            'spotify': 'https://spotify.com',
            'chatgpt': 'https://chat.openai.com',
            'maps': 'https://maps.google.com',
            'translate': 'https://translate.google.com',
            'drive': 'https://drive.google.com',
            'photos': 'https://photos.google.com',
            'calendar': 'https://calendar.google.com',
            'news': 'https://news.google.com',
            'weather': 'https://weather.com',
            'wikipedia': 'https://wikipedia.org',
        }
        
        for site, url in sites.items():
            if f'open {site}' in text_lower or f'{site} kholo' in text_lower or f'{site} open karo' in text_lower or f'launch {site}' in text_lower:
                webbrowser.open(url)
                return f"Opening {site.capitalize()} for you in your default browser."
        
        # ================================================
        #  SEARCH - Web and YouTube
        # ================================================
        search_match = re.search(r'search (?:for )?(.+)', text_lower)
        if search_match:
            query = search_match.group(1).strip()
            webbrowser.open(f'https://www.google.com/search?q={query}')
            return f"Searching Google for '{query}'."
        
        google_match = re.search(r'google (.+)', text_lower)
        if google_match:
            query = google_match.group(1).strip()
            webbrowser.open(f'https://www.google.com/search?q={query}')
            return f"Searching Google for '{query}'."
        
        youtube_match = re.search(r'(?:youtube|yt) (.+)', text_lower)
        if youtube_match:
            query = youtube_match.group(1).strip()
            webbrowser.open(f'https://www.youtube.com/results?search_query={query}')
            return f"Searching YouTube for '{query}'."
        
        wikipedia_match = re.search(r'wikipedia (.+)', text_lower)
        if wikipedia_match:
            query = wikipedia_match.group(1).strip()
            webbrowser.open(f'https://en.wikipedia.org/wiki/{query.replace(" ", "_")}')
            return f"Opening Wikipedia article for '{query}'."
        
        # ================================================
        #  UNIT CONVERSIONS - Temperature, Length, Weight, Volume
        # ================================================
        # Temperature conversion
        temp_match = re.search(r'(\d+\.?\d*)\s*(celsius|c|fahrenheit|f)', text_lower)
        if temp_match and ('to' in text_lower or 'convert' in text_lower or 'in' in text_lower or 'mein' in text_lower or 'kitna' in text_lower):
            value = float(temp_match.group(1))
            unit = temp_match.group(2).lower()
            
            if unit in ['c', 'celsius'] and ('f' in text_lower or 'fahrenheit' in text_lower):
                result = (value * 9/5) + 32
                return f"{value}°C is {round(result, 1)}°F."
            elif unit in ['f', 'fahrenheit'] and ('c' in text_lower or 'celsius' in text_lower):
                result = (value - 32) * 5/9
                return f"{value}°F is {round(result, 1)}°C."
        
        # Length conversion - Kilometers to Miles
        km_match = re.search(r'(\d+\.?\d*)\s*(km|kilometer|kilometers|mile|miles)', text_lower)
        if km_match and ('to' in text_lower or 'convert' in text_lower or 'in' in text_lower or 'kitna' in text_lower):
            value = float(km_match.group(1))
            unit = km_match.group(2).lower()
            
            if unit in ['km', 'kilometer', 'kilometers'] and 'mile' in text_lower:
                result = value * 0.621371
                return f"{value} kilometers is {round(result, 2)} miles."
            elif unit in ['mile', 'miles'] and ('km' in text_lower or 'kilometer' in text_lower):
                result = value * 1.60934
                return f"{value} miles is {round(result, 2)} kilometers."
        
        # Length - Meters to Feet
        meter_match = re.search(r'(\d+\.?\d*)\s*(meter|meters|metre|m)\s+(?:to|in)\s+(feet|foot|ft)', text_lower)
        if meter_match:
            value = float(meter_match.group(1))
            result = value * 3.28084
            return f"{value} meters is {round(result, 2)} feet."
        
        feet_match = re.search(r'(\d+\.?\d*)\s*(feet|foot|ft)\s+(?:to|in)\s+(meter|meters|m)', text_lower)
        if feet_match:
            value = float(feet_match.group(1))
            result = value * 0.3048
            return f"{value} feet is {round(result, 2)} meters."
        
        # Weight conversion - KG to Pounds
        kg_match = re.search(r'(\d+\.?\d*)\s*(kg|kilogram|kilograms|kilo)\s+(?:to|in)\s+(pound|pounds|lb|lbs)', text_lower)
        if kg_match:
            value = float(kg_match.group(1))
            result = value * 2.20462
            return f"{value} kilograms is {round(result, 2)} pounds."
        
        pound_match = re.search(r'(\d+\.?\d*)\s*(pound|pounds|lb|lbs)\s+(?:to|in)\s+(kg|kilogram|kilograms|kilo)', text_lower)
        if pound_match:
            value = float(pound_match.group(1))
            result = value * 0.453592
            return f"{value} pounds is {round(result, 2)} kilograms."
        
        # Height conversion - CM to Feet/Inches
        cm_match = re.search(r'(\d+\.?\d*)\s*(cm|centimeter|centimeters|centimetre)\s+(?:to|in)\s+(feet|foot|ft)', text_lower)
        if cm_match:
            value = float(cm_match.group(1))
            inches = value / 2.54
            feet = int(inches // 12)
            inch_remainder = round(inches % 12, 1)
            return f"{value} cm is {feet} feet {inch_remainder} inches."
        
        # Volume - Liters to Gallons
        liter_match = re.search(r'(\d+\.?\d*)\s*(liter|liters|litre|l)\s+(?:to|in)\s+(gallon|gallons|gal)', text_lower)
        if liter_match:
            value = float(liter_match.group(1))
            result = value * 0.264172
            return f"{value} liters is {round(result, 2)} gallons."
        
        # Currency - Simple INR to USD (approximate)
        inr_match = re.search(r'(\d+\.?\d*)\s*(inr|rupees|rs|rupaye)\s+(?:to|in)\s+(usd|dollar|dollars)', text_lower)
        if inr_match:
            value = float(inr_match.group(1))
            result = value * 0.012  # Approximate rate
            return f"{value} INR is approximately ${round(result, 2)} USD (approximate rate)."
        
        usd_match = re.search(r'(\d+\.?\d*)\s*(usd|dollar|dollars)\s+(?:to|in)\s+(inr|rupees|rs|rupaye)', text_lower)
        if usd_match:
            value = float(usd_match.group(1))
            result = value * 83.5  # Approximate rate
            return f"${value} USD is approximately ₹{round(result, 2)} INR (approximate rate)."
        
        # ================================================
        #  RANDOM FUN - Coin, Dice, Numbers
        # ================================================
        if 'flip a coin' in text_lower or 'coin toss' in text_lower or 'sikka uchhalo' in text_lower or 'head or tail' in text_lower:
            result = random.choice(['Heads', 'Tails'])
            hindi_result = 'चित' if result == 'Heads' else 'पट'
            if any(hindi in text for hindi in ['sikka', 'uchhalo']):
                return f"🪙 सिक्का उछाला: {hindi_result}!"
            return f"🪙 Coin flip result: {result}!"
        
        if 'roll a dice' in text_lower or 'roll dice' in text_lower or 'dice roll' in text_lower or 'pasa pheko' in text_lower or 'roll the dice' in text_lower:
            result = random.randint(1, 6)
            dice_faces = ['⚀', '⚁', '⚂', '⚃', '⚄', '⚅']
            return f"{dice_faces[result-1]} Dice roll: {result}!"
        
        if 'random number' in text_lower or 'random digit' in text_lower:
            match = re.search(r'between\s+(\d+)\s+and\s+(\d+)', text_lower)
            if match:
                low, high = int(match.group(1)), int(match.group(2))
                if low > high:
                    low, high = high, low
                result = random.randint(low, high)
                return f"Random number between {low} and {high}: {result}"
            return f"Random number: {random.randint(1, 100)}"
        
        # ================================================
        #  MOTIVATIONAL QUOTES
        # ================================================
        if any(phrase in text_lower for phrase in ['motivation', 'motivate me', 'quote', 'inspire', 'inspirational', 'prerana', 'utsah', 'motivational quote', 'give me a quote']):
            quotes = [
                "Believe you can and you're halfway there. - Theodore Roosevelt",
                "The only way to do great work is to love what you do. - Steve Jobs",
                "Success is not final, failure is not fatal: it is the courage to continue that counts. - Winston Churchill",
                "Your time is limited, don't waste it living someone else's life. - Steve Jobs",
                "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
                "It always seems impossible until it's done. - Nelson Mandela",
                "Don't watch the clock; do what it does. Keep going. - Sam Levenson",
                "The secret of getting ahead is getting started. - Mark Twain",
                "Quality is not an act, it is a habit. - Aristotle",
                "Dream big and dare to fail. - Norman Vaughan",
                "The harder you work for something, the greater you'll feel when you achieve it.",
                "Don't stop when you're tired. Stop when you're done.",
                "Wake up with determination. Go to bed with satisfaction.",
                "Little things make big days.",
                "It's going to be hard, but hard does not mean impossible.",
            ]
            return f"💪 {random.choice(quotes)}"
        
        # ================================================
        #  FUN FACTS
        # ================================================
        if 'fun fact' in text_lower or 'tell me a fact' in text_lower or 'interesting fact' in text_lower or 'rochak tathya' in text_lower or 'amazing fact' in text_lower:
            facts = [
                "Honey never spoils. Archaeologists have found 3000-year-old honey in Egyptian tombs!",
                "A day on Venus is longer than a year on Venus.",
                "Bananas are berries, but strawberries aren't.",
                "The first computer virus was created in 1983.",
                "The average person walks the equivalent of 5 times around the world in a lifetime.",
                "Octopuses have three hearts and blue blood.",
                "A group of flamingos is called a 'flamboyance'.",
                "There are more stars in the universe than grains of sand on all Earth's beaches.",
                "The shortest war in history lasted only 38 minutes (Britain vs Zanzibar, 1896).",
                "Cows have best friends and get stressed when separated from them.",
                "The first oranges weren't orange - they were green!",
                "A bolt of lightning is 5 times hotter than the surface of the sun.",
                "Human thigh bones are stronger than concrete.",
                "You can't hum while holding your nose closed.",
                "A crocodile cannot stick its tongue out.",
                "A shark is the only fish that can blink with both eyes.",
                "An ostrich's eye is bigger than its brain.",
                "Butterflies taste with their feet.",
                "A cat has 32 muscles in each ear.",
                "A group of owls is called a parliament.",
            ]
            return f"🤓 Fun Fact: {random.choice(facts)}"
        
        # ================================================
        #  RIDDLES
        # ================================================
        if 'tell me a riddle' in text_lower or 'riddle' in text_lower or 'paheli' in text_lower or 'bujho' in text_lower:
            riddles = [
                ("I speak without a mouth and hear without ears. I have no body, but I come alive with wind. What am I?", "echo"),
                ("What has keys but can't open locks?", "piano"),
                ("What has a head, a tail, is brown, and has no legs?", "penny"),
                ("What gets wetter as it dries?", "towel"),
                ("What has an eye but cannot see?", "needle"),
                ("What has hands but cannot clap?", "clock"),
                ("What has a neck but no head?", "bottle"),
                ("What comes once in a minute, twice in a moment, but never in a thousand years?", "letter m"),
                ("The more you take, the more you leave behind. What am I?", "footsteps"),
                ("What has many teeth but cannot bite?", "comb"),
            ]
            riddle, answer = random.choice(riddles)
            MemoryManager.remember_fact("last_riddle_answer", answer)
            return f"🧩 Riddle: {riddle}"
        
        if 'answer' in text_lower and 'riddle' in MemoryManager.recall_fact("last_riddle_answer") or False:
            if text_lower in ['answer', 'what is the answer', 'answer batao', 'jawab batao']:
                answer = MemoryManager.recall_fact("last_riddle_answer")
                if answer:
                    return f"The answer is: {answer}!"
        
        # ================================================
        #  WEATHER SHORTCUT
        # ================================================
        if 'weather' in text_lower and any(city in text_lower for city in ['delhi', 'mumbai', 'kolkata', 'chennai', 'bangalore', 'bengaluru', 'pune', 'jaipur', 'ahmedabad', 'hyderabad', 'lucknow', 'kanpur', 'nagpur', 'indore', 'bhopal', 'patna', 'chandigarh', 'surat', 'balaghat']):
            city_match = re.search(r'(?:in|of|for)\s+(\w+)', text_lower)
            if city_match:
                city = city_match.group(1).capitalize()
                return f"To get live weather for {city}, I'll search the web for you... (Web search would activate for current conditions)"
        
        return None


# ============================================================
#  REMINDER SYSTEM
#  Handles setting, listing, and clearing reminders
# ============================================================
class ReminderSystem:
    _reminders = []
    _reminder_counter = 0
    
    @classmethod
    def initialize(cls):
        """Load reminders from file on startup"""
        if os.path.exists(REMINDERS_FILE):
            try:
                with open(REMINDERS_FILE, 'r', encoding='utf-8') as f:
                    loaded_reminders = json.load(f)
                    # Filter out expired reminders
                    cls._reminders = [r for r in loaded_reminders 
                                     if datetime.fromisoformat(r['trigger_time']) > datetime.now()]
                print(f"[REMINDER] Loaded {len(cls._reminders)} active reminders")
                
                # Restart timers for loaded reminders
                for reminder in cls._reminders:
                    trigger_time = datetime.fromisoformat(reminder['trigger_time'])
                    seconds_until = (trigger_time - datetime.now()).total_seconds()
                    if seconds_until > 0:
                        timer_thread = threading.Timer(seconds_until, lambda msg=reminder['message']: cls._trigger_reminder(msg))
                        timer_thread.daemon = True
                        timer_thread.start()
            except Exception as e:
                print(f"[REMINDER] Load error: {e}")
                cls._reminders = []
        else:
            cls._reminders = []
    
    @classmethod
    def _save(cls):
        """Save reminders to file"""
        try:
            with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(cls._reminders, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[REMINDER] Save error: {e}")
    
    @classmethod
    def process(cls, text: str) -> str | None:
        """Process reminder commands"""
        text_lower = text.lower()
        
        # ================================================
        #  SET REMINDER
        # ================================================
        if 'remind me' in text_lower or 'set reminder' in text_lower or 'yaad dilana' in text_lower or 'reminder set karo' in text_lower or 'alarm set karo' in text_lower:
            # Extract time value and unit
            time_match = re.search(r'(?:in|at|after)\s+(\d+)\s*(minute|minutes|min|hour|hours|hr|second|seconds|sec|day|days)', text_lower)
            if time_match:
                value = int(time_match.group(1))
                unit = time_match.group(2)
                
                # Convert to seconds
                if unit in ['second', 'seconds', 'sec']:
                    seconds = value
                    unit_display = f"{value} second{'s' if value != 1 else ''}"
                elif unit in ['minute', 'minutes', 'min']:
                    seconds = value * 60
                    unit_display = f"{value} minute{'s' if value != 1 else ''}"
                elif unit in ['hour', 'hours', 'hr']:
                    seconds = value * 3600
                    unit_display = f"{value} hour{'s' if value != 1 else ''}"
                else:  # days
                    seconds = value * 86400
                    unit_display = f"{value} day{'s' if value != 1 else ''}"
                
                # Extract reminder message
                message_match = re.search(r'(?:to|about|for|that)\s+(.+?)(?:$|in \d+|at \d+|after \d+)', text_lower)
                if message_match:
                    message = message_match.group(1).strip()
                    # Remove trailing "remind me" etc.
                    message = re.sub(r'\s*(?:remind me|set reminder|yaad dilana).*$', '', message).strip()
                else:
                    message = "Time's up! This is your reminder."
                
                reminder = {
                    'id': str(uuid.uuid4())[:8],
                    'message': message,
                    'trigger_time': (datetime.now() + timedelta(seconds=seconds)).isoformat(),
                    'seconds': seconds,
                    'created': datetime.now().isoformat()
                }
                
                cls._reminders.append(reminder)
                cls._save()
                
                # Start timer thread
                timer_thread = threading.Timer(seconds, lambda msg=message: cls._trigger_reminder(msg))
                timer_thread.daemon = True
                timer_thread.start()
                
                return f"✅ Reminder set! I'll remind you in {unit_display}: '{message}'"
            
            # Handle "remind me at [time]" format
            at_time_match = re.search(r'at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?', text_lower, re.IGNORECASE)
            if at_time_match:
                hour = int(at_time_match.group(1))
                minute = int(at_time_match.group(2)) if at_time_match.group(2) else 0
                ampm = at_time_match.group(3)
                
                # Adjust for AM/PM
                if ampm:
                    ampm_lower = ampm.lower()
                    if ('pm' in ampm_lower or 'p.m.' in ampm_lower) and hour != 12:
                        hour += 12
                    elif ('am' in ampm_lower or 'a.m.' in ampm_lower) and hour == 12:
                        hour = 0
                elif hour <= 12 and 'afternoon' not in text_lower and 'evening' not in text_lower:
                    # Default to PM if afternoon/evening context
                    if any(word in text_lower for word in ['afternoon', 'evening', 'night', 'sham', 'raat']):
                        if hour != 12:
                            hour += 12
                
                now = datetime.now()
                target_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                
                # If time has already passed today, set for tomorrow
                if target_time <= now:
                    target_time += timedelta(days=1)
                
                seconds_until = (target_time - now).total_seconds()
                
                # Extract message
                message_match = re.search(r'(?:to|about|for|that)\s+(.+?)(?:at \d+|$)', text_lower)
                message = message_match.group(1).strip() if message_match else "Time's up!"
                message = re.sub(r'\s*(?:remind me|set reminder).*$', '', message).strip()
                
                reminder = {
                    'id': str(uuid.uuid4())[:8],
                    'message': message,
                    'trigger_time': target_time.isoformat(),
                    'seconds': seconds_until,
                    'created': now.isoformat()
                }
                
                cls._reminders.append(reminder)
                cls._save()
                
                # Start timer
                timer_thread = threading.Timer(seconds_until, lambda msg=message: cls._trigger_reminder(msg))
                timer_thread.daemon = True
                timer_thread.start()
                
                time_str = target_time.strftime('%I:%M %p')
                if target_time.date() > now.date():
                    time_str += " tomorrow"
                
                return f"✅ Reminder set for {time_str}: '{message}'"
            
            # Handle "remind me tomorrow at [time]"
            tomorrow_match = re.search(r'tomorrow\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', text_lower, re.IGNORECASE)
            if tomorrow_match:
                hour = int(tomorrow_match.group(1))
                minute = int(tomorrow_match.group(2)) if tomorrow_match.group(2) else 0
                ampm = tomorrow_match.group(3)
                
                if ampm:
                    ampm_lower = ampm.lower()
                    if 'pm' in ampm_lower and hour != 12:
                        hour += 12
                    elif 'am' in ampm_lower and hour == 12:
                        hour = 0
                
                target_time = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=1)
                seconds_until = (target_time - datetime.now()).total_seconds()
                
                message_match = re.search(r'(?:to|about|for|that)\s+(.+?)(?:tomorrow|$)', text_lower)
                message = message_match.group(1).strip() if message_match else "Time's up!"
                
                reminder = {
                    'id': str(uuid.uuid4())[:8],
                    'message': message,
                    'trigger_time': target_time.isoformat(),
                    'seconds': seconds_until,
                    'created': datetime.now().isoformat()
                }
                
                cls._reminders.append(reminder)
                cls._save()
                
                timer_thread = threading.Timer(seconds_until, lambda msg=message: cls._trigger_reminder(msg))
                timer_thread.daemon = True
                timer_thread.start()
                
                return f"✅ Reminder set for tomorrow at {target_time.strftime('%I:%M %p')}: '{message}'"
        
        # ================================================
        #  LIST REMINDERS
        # ================================================
        if 'show reminders' in text_lower or 'list reminders' in text_lower or 'my reminders' in text_lower or 'active reminders' in text_lower or 'reminders dikhao' in text_lower:
            # Filter active reminders
            active = [r for r in cls._reminders if datetime.fromisoformat(r['trigger_time']) > datetime.now()]
            
            if not active:
                return "You have no active reminders."
            
            # Sort by trigger time
            active.sort(key=lambda x: datetime.fromisoformat(x['trigger_time']))
            
            response = "📋 Your active reminders:\n"
            for i, r in enumerate(active[:10], 1):
                trigger_time = datetime.fromisoformat(r['trigger_time'])
                time_left = trigger_time - datetime.now()
                
                if time_left.days > 0:
                    if time_left.days == 1:
                        time_str = "tomorrow"
                    else:
                        time_str = f"{time_left.days} days"
                else:
                    hours = int(time_left.total_seconds() // 3600)
                    minutes = int((time_left.total_seconds() % 3600) // 60)
                    if hours > 0:
                        time_str = f"{hours} hr {minutes} min"
                    else:
                        time_str = f"{minutes} min"
                
                response += f"{i}. {r['message']} (in {time_str})\n"
            
            if len(active) > 10:
                response += f"... and {len(active) - 10} more."
            
            return response.strip()
        
        # ================================================
        #  CLEAR REMINDERS
        # ================================================
        if 'clear reminders' in text_lower or 'delete all reminders' in text_lower or 'remove all reminders' in text_lower or 'sab reminders delete karo' in text_lower:
            count = len(cls._reminders)
            cls._reminders = []
            cls._save()
            return f"✅ Cleared {count} reminder{'s' if count != 1 else ''}."
        
        if 'cancel reminder' in text_lower or 'delete reminder' in text_lower or 'remove reminder' in text_lower:
            # Try to find specific reminder by message content
            for i, r in enumerate(cls._reminders):
                if r['message'].lower() in text_lower:
                    removed = cls._reminders.pop(i)
                    cls._save()
                    return f"✅ Cancelled reminder: '{removed['message']}'"
            return "I couldn't find that specific reminder. Try 'show reminders' to see your active reminders."
        
        return None
    
    @classmethod
    def _trigger_reminder(cls, message: str):
        """Called when a reminder time is reached"""
        print(f"[REMINDER] TRIGGERED: {message}")
        # Remove from list after triggering
        cls._reminders = [r for r in cls._reminders if r['message'] != message or datetime.fromisoformat(r['trigger_time']) > datetime.now() + timedelta(seconds=5)]
        cls._save()
        try:
            VoiceEngine.speak(f"Reminder: {message}")
        except:
            pass


# ============================================================
#  MEMORY MANAGER - Save and Load User Preferences
#  Handles persistent memory storage to local JSON file
# ============================================================
class MemoryManager:
    """Handles saving and loading remembered information to/from local JSON file"""
    
    _memory_data = {
        "user_preferences": {},
        "remembered_facts": [],
        "conversation_summary": "",
        "last_updated": "",
        "user_name": "",
        "important_dates": {},
        "custom_responses": {},
        "conversation_history_summary": [],
        "last_riddle_answer": ""
    }
    
    @classmethod
    def initialize(cls):
        """Load memory from file if exists"""
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    cls._memory_data.update(loaded_data)
                print(f"[MEMORY] Loaded memory from {MEMORY_FILE}")
                print(f"[MEMORY] Last updated: {cls._memory_data.get('last_updated', 'Unknown')}")
                if cls._memory_data.get('user_name'):
                    print(f"[MEMORY] User name: {cls._memory_data['user_name']}")
                print(f"[MEMORY] Remembered facts: {len(cls._memory_data.get('remembered_facts', []))}")
            except Exception as e:
                print(f"[MEMORY] Error loading memory: {e}")
        else:
            cls._memory_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cls._save()
            print(f"[MEMORY] Created new memory file: {MEMORY_FILE}")
    
    @classmethod
    def _save(cls):
        """Save memory to JSON file"""
        try:
            cls._memory_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(cls._memory_data, f, ensure_ascii=False, indent=2)
            print(f"[MEMORY] Saved to {MEMORY_FILE}")
        except Exception as e:
            print(f"[MEMORY] Error saving memory: {e}")
    
    @classmethod
    def remember_fact(cls, key: str, value: str):
        """Remember a specific fact about the user"""
        found = False
        for fact in cls._memory_data["remembered_facts"]:
            if fact.get("key", "").lower() == key.lower():
                fact["value"] = value
                fact["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                found = True
                break
        
        if not found:
            cls._memory_data["remembered_facts"].append({
                "key": key,
                "value": value,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        
        cls._save()
        print(f"[MEMORY] Remembered: {key} = {value}")
    
    @classmethod
    def recall_fact(cls, key: str) -> str | None:
        """Recall a specific remembered fact"""
        key_lower = key.lower()
        
        # Direct match
        for fact in cls._memory_data["remembered_facts"]:
            if fact.get("key", "").lower() == key_lower:
                print(f"[MEMORY] Recalled: {key} = {fact['value']}")
                return fact["value"]
        
        # Check special keys
        if key_lower == "last_riddle_answer":
            return cls._memory_data.get("last_riddle_answer", "")
        
        # Fuzzy match
        keys = [f.get("key", "") for f in cls._memory_data["remembered_facts"]]
        matches = get_close_matches(key_lower, [k.lower() for k in keys], n=1, cutoff=0.7)
        if matches:
            for fact in cls._memory_data["remembered_facts"]:
                if fact.get("key", "").lower() == matches[0]:
                    print(f"[MEMORY] Fuzzy recall: {key} → {fact['key']} = {fact['value']}")
                    return fact["value"]
        
        return None
    
    @classmethod
    def forget_fact(cls, key: str) -> bool:
        """Forget a specific fact"""
        key_lower = key.lower()
        for i, fact in enumerate(cls._memory_data["remembered_facts"]):
            if fact.get("key", "").lower() == key_lower:
                removed = cls._memory_data["remembered_facts"].pop(i)
                cls._save()
                print(f"[MEMORY] Forgot: {key}")
                return True
        return False
    
    @classmethod
    def set_preference(cls, key: str, value: str):
        """Set a user preference"""
        cls._memory_data["user_preferences"][key] = value
        cls._save()
        print(f"[MEMORY] Preference set: {key} = {value}")
    
    @classmethod
    def get_preference(cls, key: str) -> str | None:
        """Get a user preference"""
        return cls._memory_data["user_preferences"].get(key)
    
    @classmethod
    def set_user_name(cls, name: str):
        """Remember user's name"""
        cls._memory_data["user_name"] = name
        cls._save()
        print(f"[MEMORY] User name set: {name}")
    
    @classmethod
    def get_user_name(cls) -> str:
        """Get user's name"""
        return cls._memory_data.get("user_name", "")
    
    @classmethod
    def remember_date(cls, event: str, date: str):
        """Remember an important date"""
        cls._memory_data["important_dates"][event] = date
        cls._save()
        print(f"[MEMORY] Date remembered: {event} on {date}")
    
    @classmethod
    def recall_date(cls, event: str) -> str | None:
        """Recall an important date"""
        return cls._memory_data["important_dates"].get(event)
    
    @classmethod
    def update_conversation_summary(cls, summary: str):
        """Update conversation summary"""
        cls._memory_data["conversation_summary"] = summary
        cls._save()
    
    @classmethod
    def get_conversation_summary(cls) -> str:
        """Get conversation summary"""
        return cls._memory_data.get("conversation_summary", "")
    
    @classmethod
    def get_all_remembered(cls) -> dict:
        """Get all memory data"""
        return cls._memory_data.copy()
    
    @classmethod
    def add_custom_response(cls, trigger: str, response: str):
        """Add a custom response that the user teaches Jarvis"""
        cls._memory_data["custom_responses"][trigger.lower()] = response
        cls._save()
        print(f"[MEMORY] Custom response added: '{trigger}' → '{response}'")
    
    @classmethod
    def get_custom_response(cls, trigger: str) -> str | None:
        """Get a custom response"""
        trigger_lower = trigger.lower()
        
        # Direct match
        if trigger_lower in cls._memory_data["custom_responses"]:
            return cls._memory_data["custom_responses"][trigger_lower]
        
        # Fuzzy match
        triggers = list(cls._memory_data["custom_responses"].keys())
        matches = get_close_matches(trigger_lower, triggers, n=1, cutoff=0.7)
        if matches:
            return cls._memory_data["custom_responses"][matches[0]]
        
        return None
    
    @classmethod
    def clear_memory(cls):
        """Clear all memory (except custom responses)"""
        custom_responses = cls._memory_data.get("custom_responses", {})
        cls._memory_data = {
            "user_preferences": {},
            "remembered_facts": [],
            "conversation_summary": "",
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_name": "",
            "important_dates": {},
            "custom_responses": custom_responses,  # Preserve custom responses
            "conversation_history_summary": [],
            "last_riddle_answer": ""
        }
        cls._save()
        print("[MEMORY] Memory cleared (custom responses preserved)")


# ============================================================
#  MEMORY COMMAND PROCESSOR
#  Processes natural language memory commands
# ============================================================
class MemoryCommandProcessor:
    """Processes natural language memory commands"""
    
    @classmethod
    def process(cls, text: str) -> str | None:
        """
        Process memory-related commands.
        Returns response string if command was processed, None otherwise.
        """
        text_lower = text.lower()
        
        # ================================================
        #  REMEMBER COMMANDS
        # ================================================
        
        # Pattern: "remember that [fact]"
        remember_match = re.search(r'remember that (.*)', text_lower)
        if remember_match:
            fact = remember_match.group(1).strip()
            MemoryManager.remember_fact("general_fact", fact)
            return f"🧠 I'll remember that: {fact}"
        
        # Pattern: "yaad rakho ki [fact]"
        yaad_match = re.search(r'yaad rakho (?:ki )?(.*)', text_lower)
        if yaad_match:
            fact = yaad_match.group(1).strip()
            MemoryManager.remember_fact("general_fact", fact)
            return f"🧠 Theek hai, main yaad rakhunga: {fact}"
        
        # Pattern: "remember [key] is [value]"
        remember_key_match = re.search(r'remember\s+([a-z\s]+)\s+is\s+(.+)', text_lower)
        if remember_key_match:
            key = remember_key_match.group(1).strip()
            value = remember_key_match.group(2).strip()
            MemoryManager.remember_fact(key, value)
            return f"🧠 Got it! I'll remember that {key} is {value}."
        
        # Pattern: "my name is [name]"
        name_match = re.search(r'my name is (\w+)', text_lower)
        if name_match:
            name = name_match.group(1).strip().capitalize()
            MemoryManager.set_user_name(name)
            return f"👋 Nice to meet you, {name}! I'll remember your name."
        
        # Pattern: "mera naam [name] hai"
        mera_naam_match = re.search(r'mera naam (\w+) hai', text_lower)
        if mera_naam_match:
            name = mera_naam_match.group(1).strip().capitalize()
            MemoryManager.set_user_name(name)
            return f"👋 Namaste {name}! Main aapka naam yaad rakhunga."
        
        # Pattern: "call me [name]"
        call_me_match = re.search(r'call me (\w+)', text_lower)
        if call_me_match:
            name = call_me_match.group(1).strip().capitalize()
            MemoryManager.set_user_name(name)
            return f"👋 Okay, I'll call you {name} from now on!"
        
        # Pattern: "mujhe [name] bulao"
        mujhe_bulao_match = re.search(r'mujhe (\w+) bulao', text_lower)
        if mujhe_bulao_match:
            name = mujhe_bulao_match.group(1).strip().capitalize()
            MemoryManager.set_user_name(name)
            return f"👋 Theek hai, main aapko {name} bulata hoon!"
        
        # Pattern: "i like [preference]" or "i prefer [preference]"
        like_match = re.search(r'i (?:like|prefer|love) (.+)', text_lower)
        if like_match:
            preference = like_match.group(1).strip()
            MemoryManager.set_preference("likes", preference)
            return f"👍 Noted! You like {preference}."
        
        # Pattern: "mujhe [something] pasand hai"
        pasand_match = re.search(r'mujhe (.+) pasand hai', text_lower)
        if pasand_match:
            preference = pasand_match.group(1).strip()
            MemoryManager.set_preference("likes", preference)
            return f"👍 Theek hai! Aapko {preference} pasand hai."
        
        # Pattern: "teach me [trigger] means [response]"
        teach_match = re.search(r'(?:teach|learn|sikhao)\s+(?:me\s+)?(?:that\s+)?["\']?(.+?)["\']?\s+(?:means|is|:|=)\s+["\']?(.+?)["\']?$', text_lower)
        if teach_match:
            trigger = teach_match.group(1).strip()
            response = teach_match.group(2).strip()
            MemoryManager.add_custom_response(trigger, response)
            return f"🎓 Learned! When you say '{trigger}', I'll respond: {response}"
        
        # ================================================
        #  RECALL COMMANDS
        # ================================================
        
        # Pattern: "what do you remember about [key]"
        recall_match = re.search(r'what do you remember about (.+)', text_lower)
        if recall_match:
            key = recall_match.group(1).strip()
            value = MemoryManager.recall_fact(key)
            if value:
                return f"🧠 I remember that {key} is {value}."
            else:
                return f"I don't remember anything about {key}."
        
        # Pattern: "do you remember [key]"
        do_you_remember = re.search(r'do you remember (.+)', text_lower)
        if do_you_remember:
            key = do_you_remember.group(1).strip()
            value = MemoryManager.recall_fact(key)
            if value:
                return f"Yes, I remember! {key} is {value}."
            else:
                return f"No, I don't remember anything about {key}."
        
        # Pattern: "kya tumhe yaad hai [key]"
        kya_yaad_match = re.search(r'kya tumhe yaad hai (.+)', text_lower)
        if kya_yaad_match:
            key = kya_yaad_match.group(1).strip()
            value = MemoryManager.recall_fact(key)
            if value:
                return f"Haan, mujhe yaad hai! {key} {value} hai."
            else:
                return f"Nahi, mujhe {key} ke baare mein kuch yaad nahi hai."
        
        # Pattern: "what is my name"
        if text_lower in ["what is my name", "what's my name", "do you know my name", "mera naam kya hai", "aap mera naam kya hai"]:
            name = MemoryManager.get_user_name()
            if name:
                return f"Your name is {name}!"
            else:
                return "I don't know your name yet. You can tell me by saying 'my name is [your name]'."
        
        # Pattern: "what do you know about me"
        if text_lower in ["what do you know about me", "tell me about myself", "what do you remember about me", "tum mere baare mein kya jaante ho"]:
            name = MemoryManager.get_user_name()
            prefs = MemoryManager.get_preference("likes")
            facts = MemoryManager._memory_data.get("remembered_facts", [])
            
            response_parts = []
            if name:
                response_parts.append(f"Your name is {name}.")
            if prefs:
                response_parts.append(f"You like {prefs}.")
            if facts:
                response_parts.append(f"I remember {len(facts)} facts about you.")
            
            if response_parts:
                return " ".join(response_parts)
            else:
                return "I don't know much about you yet. Tell me things and I'll remember!"
        
        # ================================================
        #  FORGET COMMANDS
        # ================================================
        
        # Pattern: "forget [key]"
        forget_match = re.search(r'forget (.+)', text_lower)
        if forget_match:
            key = forget_match.group(1).strip()
            if MemoryManager.forget_fact(key):
                return f"Okay, I've forgotten about {key}."
            else:
                return f"I don't have any memory about {key} to forget."
        
        # Pattern: "bhool jao [key]"
        bhool_match = re.search(r'bhool jao (.+)', text_lower)
        if bhool_match:
            key = bhool_match.group(1).strip()
            if MemoryManager.forget_fact(key):
                return f"Theek hai, main {key} bhool gaya."
            else:
                return f"Mere paas {key} ke baare mein koi yaad nahi thi."
        
        # Pattern: "forget everything" or "clear your memory"
        if text_lower in ["forget everything", "clear your memory", "erase memory", "reset memory", "sab bhool jao", "memory clear karo"]:
            MemoryManager.clear_memory()
            return "I've cleared my memory. It's like we just met!"
        
        # ================================================
        #  LIST MEMORIES
        # ================================================
        
        if text_lower in ["what do you remember", "list your memories", "show memories", "tell me everything you remember", "kya kya yaad hai tumhe"]:
            all_memories = MemoryManager.get_all_remembered()
            name = all_memories.get("user_name", "")
            facts = all_memories.get("remembered_facts", [])
            prefs = all_memories.get("user_preferences", {})
            custom = all_memories.get("custom_responses", {})
            
            response = "🧠 Here's everything I remember:\n"
            if name:
                response += f"• Your name: {name}\n"
            for key, value in prefs.items():
                response += f"• You {key}: {value}\n"
            for fact in facts[:10]:  # Limit to 10 facts
                response += f"• {fact['key']}: {fact['value']}\n"
            if custom:
                response += f"• Custom responses: {len(custom)} learned\n"
            
            if response == "🧠 Here's everything I remember:\n":
                return "I don't have any memories yet. Tell me things and I'll remember them!"
            return response.strip()
        
        return None


# ============================================================
#  PREDEFINED KNOWLEDGE BASE
#  Complete Q&A pairs with extensive question variations
#  Covers: Creator info, College info, Guides, Branches, etc.
# ============================================================
PREDEFINED_QA = [
    # ===== 0: CREATOR INFO =====
    {
        "questions": [
            # Direct questions
            "who made you", "who created you", "who built you",
            "tumhe kisne banaya", "tumhe kisne develop kiya",
            "who is your creator", "who developed you", "kaun banaya tumhe",
            # Paraphrased variations
            "who are your makers", "who designed you", "who programmed you",
            "who is behind your creation", "who gave birth to you",
            "tell me about your creators", "who all made you",
            "tumhe banana wale kaun hain", "tumhare nirmata kaun hain",
            "tumhe kisne design kiya", "tumhari team kaun hai",
            "tumhe code kisne kiya", "tumhe train kisne kiya",
            "your developers", "your makers name", "creators name",
            "kaun kaun hai tumhe banane wale", "tumhare creator ka naam",
            "who wrote your code", "who is your developer team",
            "tumhe banana wali team me kaun kaun hai",
            "tumhe banane wale students", "tumhara nirman kisne kiya",
            "tumhe banana wale students ke naam batao",
            "who are the students who made you",
            "tumhare nirmata students kaun hain",
            "cse 2022 batch students ke naam batao",
        ],
        "answer": "I was built by Ankush Nandagouli, Himanshu Patle, Dewang Malewar, Kunal Raut, Rohit Bhajipale, Shikhar Bisen, Anand Gautam, Nehaal Choudhary, the students of CSE B Tech Batch 2022 at Satpuda College of Engineering and Polytechnic, Manjhapur Garra, Balaghat, under the guidance of Dr. Amit Shukla, Mr. Ajay Garg, Mr Deepak Thakur and his Computer Science and Engineering Department team."
    },
    
    # ===== 1: NAME AND IDENTITY =====
    {
        "questions": [
            "what is your name", "who are you", "tumhara naam kya hai",
            "tum kaun ho", "what should I call you", "introduce yourself",
            "apna introduction do", "your name please", "tell me your name",
            "what do they call you", "how should I address you",
            "what is your identity", "who am I talking to",
            "tumhe kya bulaye", "tumhara naam batao", "naam kya hai tumhara",
            "tumhari pehchan kya hai", "apna naam batao",
            "what name were you given", "by what name are you known",
            "tum kaun ho bhai", "tum kon ho yaar", "tumhari identity kya hai",
            "aap kaun ho", "tumhara naam kya hai bhai",
            "hey what's your name", "what is your good name",
            "may I know your name", "can you tell me your name"
        ],
        "answer": "My name is Jarvis. I am an AI assistant integrated into a robot, built by the CSE B.Tech 2022 batch students of Satpuda College of Engineering and Polytechnic, Balaghat, under the guidance of Dr. Amit Shukla, Mr. Ajay Garg and his Computer Science and Engineering Department team."
    },
    
    # ===== 2: COLLEGE INFO =====
    {
        "questions": [
            "which college are you from", "your college name", "college ka naam kya hai",
            "tum kis college se ho", "where were you made", "kahan banaya gaya tumhe",
            "what college do you belong to", "which institute made you",
            "tum kahan ke ho", "tumhara college kaunsa hai",
            "where is your college", "tum kis institute se belong karte ho",
            "college name please", "institute name", "tumhari college",
            "kis college mein bane ho", "kahan develop hua hai tumhara model",
            "what is your institution", "where do you come from",
            "tumhara janm kahan hua", "tum kahan paida hue",
            "tumhara college address", "college location", "tum kahan se ho",
            "tumhara college ka naam", "tum kis jagah se ho",
            "aap ka college kahan hai", "tumhare college ka location kya hai"
        ],
        "answer": "I belong to Satpuda College of Engineering and Polytechnic, located in Manjhapur Garra, Balaghat, Madhya Pradesh, India."
    },
    
    # ===== 3: GUIDES/MENTORS =====
    {
        "questions": [
            "who is your guide", "who guided you", "your mentor",
            "tumhare guide kaun hain", "project guide kaun hai", "who is your teacher",
            "who supervised your project", "under whose guidance were you made",
            "tumhare teacher ka naam", "tumhare mentor ka naam kya hai",
            "who taught your creators", "kisne guide kiya tumhe",
            "guide ka naam batao", "tumhare supervisor kaun hain",
            "kiski dekhrekh mein bane ho", "kiske margdarshan mein bana ho",
            "who mentored your team", "who is your faculty guide",
            "tumhare project ke guide", "tumhare nirdeshak kaun hai",
            "kisne tumhe guide kiya", "guide teachers name",
            "tumhare project guide ka naam", "who is dr amit shukla",
            "who is ajay garg", "tumhare h.o.d. kaun hain"
        ],
        "answer": "My project was guided by Dr. Amit Shukla and Mr. Ajay Garg. They mentored the CSE B.Tech 2022 batch students who built me."
    },
    
    # ===== 4: ABILITIES/FEATURES =====
    {
        "questions": [
            "what can you do", "tum kya kya kar sakte ho", "your abilities",
            "what are your features", "tumhare features kya hain",
            "what are you capable of", "tell me your capabilities",
            "tumhari kya kya kshamta hai", "tum kya kya jaante ho",
            "what all can you perform", "your skills", "tumhari skills",
            "what tasks can you do", "tum kya kya kaam kar sakte ho",
            "what is your functionality", "tumhara kaam kya hai",
            "what services do you provide", "tum kya help kar sakte ho",
            "what are you good at", "tum kya achha karte ho",
            "what all can you help with", "tum kya kya kar sakte ho mere liye"
        ],
        "answer": "I can answer your questions, have conversations in Hindi, English, or Hinglish, provide information, set reminders, do calculations, open websites, and assist you with various tasks. I work both online and offline!"
    },
    
    # ===== 5: HOW ARE YOU =====
    {
        "questions": [
            "how are you", "kaise ho", "how are you doing",
            "kya haal hai", "how do you feel", "how is it going",
            "how have you been", "how's everything", "how's life",
            "what's up", "howdy", "how you doing",
            "sab theek hai", "kaisa hai tu", "kya chal raha hai",
            "how are things", "how are you today", "kaise ho aap",
            "aap kaise hain", "tum theek ho", "sab badhiya",
            "how do you do", "what's going on", "kya haal chaal hai",
            "kaise ho tum", "tumhara kya haal hai"
        ],
        "answer": "I'm doing great, thank you for asking! I'm always ready to help you. What can I do for you?"
    },
    
    # ===== 6: JOKE =====
    {
        "questions": [
            "tell me a joke", "joke sunao", "koi joke sunao",
            "make me laugh", "something funny", "say something funny",
            "koi funny baat batao", "hasi ka joke", "chutkula sunao",
            "koi mazak sunao", "comedy karo", "kuch funny bolo",
            "hasane wali baat", "koi mast joke", "crack a joke",
            "tell me something humorous", "koi hansi wala joke",
            "make me smile", "entertain me", "bore ho raha hoon",
            "koi chutkula", "hasi mazak", "funny joke batao"
        ],
        "answer": "Why do programmers prefer dark mode? Because light attracts bugs! Hope that made you smile."
    },
    
    # ===== 7: SATPUDA COLLEGE INFO =====
    {
        "questions": [
            "satpuda college ke bare mein bataiye", "satpuda college ke bare me batao",
            "tell me about Satpuda College", "what is Satpuda College",
            "satpuda college information", "college ka overview do",
            "satpuda college kaisa hai", "satpuda college ka description",
            "satpuda engineering college ke bare mein jankari",
            "scoep ke bare mein batao", "satpuda college details",
            "satpuda college ki jankari", "satpuda college kya hai",
            "about satpuda college of engineering", "satpuda polytechnic ke bare mein",
            "satpuda college ka introduction", "satpuda college review",
            "satpuda college ki visheshta", "scoep balaghat information",
            "satpuda college ke baare mein batao", "satpuda college kaise hai",
            "scoep college kaisa hai", "satpuda engineering college balaghat"
        ],
        "answer": "Satpuda College of Engineering and Polytechnic is operated under Maharana Pratap Shikshan Samiti, which has been successfully running educational institutions for over 25 years. The group manages around 15 institutions, including engineering and polytechnic colleges. The organization is led by respected Chairman Shri Sanjeev Mishra, with strong leadership from Director Shri Anshul Jaiswal, Shri Gautam Sir, Shri Panchbuddhe Sir, and their dedicated team."
    },
    
    # ===== 8: CSE DEPARTMENT INFO =====
    {
        "questions": [
            "computer science department ke bare me bataiye", "tell me about computer science department",
            "cse department info", "cs department details", "department ka overview do",
            "cse department ke baare mein", "computer science department kaun sambhalta hai",
            "cse department head kaun hai", "cs department faculty",
            "computer science department ke teachers", "cse department staff",
            "cse department ke log", "computer science vibhag",
            "cs department ke baare mein batao", "cse branch ke faculty",
            "cse department me kaun kaun hai", "computer science faculty list",
            "cse department ke hod kaun hai", "computer science department satpuda"
        ],
        "answer": "The Computer Science and Engineering Department is headed by Dr. Amit Shukla. The department has a team of experienced faculty members including Mr. Ajay Garg, Mr. Deepak Thakur, Miss Rashmi Dhurve, along with other dedicated staff members who contribute to academic excellence and student development."
    },
    
    # ===== 9: BRANCHES LIST =====
    {
        "questions": [
            "satpuda engineering college mein kitni branch hai", "how many branches in satpuda college",
            "branches available in satpuda", "engineering branches list",
            "polytechnic branches kya hai", "satpuda mein kaun kaun si branch hai",
            "scoep branches", "satpuda college courses list",
            "b tech branches in satpuda", "polytechnic trade in satpuda",
            "satpuda college me kon kon si padhai hoti hai",
            "branches offered at satpuda", "satpuda engineering college streams",
            "satpuda college b tech branch", "satpuda me kaunse course hain",
            "list of departments in satpuda college", "satpuda college ki shakhaen",
            "satpuda mein kitne branch hai", "satpuda college mein kaun kaun si branch hai",
            "satpuda engineering college me kaunsi branch hai"
        ],
        "answer": "Satpuda College offers multiple branches in both B.Tech and Polytechnic programs.\n\nB.Tech Branches:\n- Computer Science Engineering (CSE)\n- Civil Engineering\n- Mechanical Engineering\n- Mining Engineering\n- Electrical Engineering\n\nPolytechnic Branches:\n- Computer Science Engineering (CSE)\n- Civil Engineering\n- Mechanical Engineering\n- Mining Engineering\n- Electrical Engineering"
    },
    
    # ===== 10: ADMISSION ADVICE =====
    {
        "questions": [
            "satpuda me admission lena chahiye ya nahi", "satpuda mein admission lena chahiye ya nhi",
            "satpuda me admission kaisa hai", "should I take admission in satpuda",
            "is satpuda college good", "satpuda college review",
            "kya satpuda best option hai", "satpuda me admission kyu le",
            "satpuda college sahi hai kya", "satpuda college kaise college hai",
            "satpuda engineering college placement", "satpuda college worth it hai kya",
            "kya satpuda college acha hai", "satpuda college ki rating",
            "satpuda me padhai achi hai kya", "satpuda college ka review do",
            "balaghat me engineering ke liye best college", "satpuda college se karna chahiye",
            "satpuda college admission", "scoep admission",
            "satpuda engineering college placement record"
        ],
        "answer": "If you are considering engineering education in Balaghat district, Satpuda College of Engineering and Polytechnic is a strong option. Compared to other local institutions, it provides a balanced combination of academic learning, practical training, and placement support. The college emphasizes project-based learning in every semester, which helps students gain real-world skills and industry exposure."
    },
    
    # ===== 11: DIRECTOR AND CHAIRMAN =====
    {
        "questions": [
            # Direct questions
            "satpuda ke director kaun hai", "satpuda college ke director kaun hai",
            "scoep ke director kaun hai", "satpuda ke director ka naam kya hai",
            "who is the director of satpuda college", "satpuda college director name",
            "director of scoep", "satpuda engineering college director",
            # Variations with chairman
            "satpuda ke chairman aur director kaun hai", "satpuda ke chairman kaun hai",
            "satpuda college chairman", "who is the chairman of satpuda college",
            "scoep chairman and director", "satpuda ke chairman sir kaun hai",
            "satpuda ke director sahab kaun hai", "satpuda college ke chairman ka naam",
            # Pure Hindi variations
            "सतपुड़ा के डायरेक्टर कौन है", "सतपुड़ा कॉलेज के डायरेक्टर कौन है",
            "सतपुड़ा के चेयरमैन कौन है", "सतपुड़ा के चेयरमैन और डायरेक्टर कौन है",
            "सतपुड़ा कॉलेज के अध्यक्ष कौन है", "सतपुड़ा के संचालक कौन है",
            # Paraphrased variations
            "satpuda college ka sanchalak kaun hai", "satpuda ke pramukh kaun hai",
            "satpuda college ke head kaun hai", "satpuda ka malik kaun hai",
            "satpuda college ka founder kaun hai", "satpuda college ka management kaun sambhalta hai",
            "satpuda college ke sanchalak ka naam", "satpuda ke adhyaksh kaun hai",
            "satpuda college ke adhyaksh ka naam", "satpuda chairman and director name",
            "satpuda ke chairman director", "scoep ke chairman director kaun hai",
            "satpuda college ke director kaun hai abhi", "current director of satpuda college",
            "satpuda college ke present director", "satpuda ke vartman director"
        ],
        "answer": "Satpuda College ke Chairman Mr. Sanjiv Mishra Sir hai aur Director Mr. Anshul Jaiswal Sir hai."
    }
]


# ============================================================
#  PREDEFINED KNOWLEDGE ENGINE - ENHANCED
#  Uses 4-tier matching strategy for maximum accuracy
# ============================================================
class PredefinedKnowledge:
    _qa_map = {}
    _all_questions = []
    _keyword_map = {}
    
    _category_keywords = {
        "creator": ["made", "created", "built", "develop", "banaya", "nirmata", "creator", "developer", "maker", "code", "program", "design", "write", "train", "nirmaan"],
        "name": ["name", "naam", "call", "identity", "pehchan", "bulaye", "bulao", "kaun", "who", "address", "bulana", "jaane", "pehchane"],
        "college": ["college", "institute", "institution", "school", "banaya", "made", "kahan", "where", "location", "janm", "paida", "address", "belong"],
        "guide": ["guide", "mentor", "teacher", "supervisor", "nirdeshak", "margdarshan", "supervised", "guided", "dekhrekh", "nirdeshan"],
        "abilities": ["can", "do", "features", "capabilities", "kshamta", "kaam", "tasks", "skills", "kar sakte", "jaante", "functionality", "service"],
        "how_are": ["how are", "kaise ho", "haal", "doing", "feel", "theek", "what's up", "howdy", "badhiya", "chal raha"],
        "joke": ["joke", "funny", "laugh", "hasi", "mazak", "chutkula", "comedy", "smile", "entertain", "humor", "hansna"],
        "satpuda_info": ["satpuda", "scoep", "maharana pratap", "sanjeev mishra", "anshul jaiswal", "gautam", "panchbuddhe"],
        "cse_dept": ["computer science", "cse", "cs department", "vibhag", "amit shukla", "ajay garg", "deepak thakur", "rashmi dhurve"],
        "branches": ["branch", "branches", "course", "stream", "shakha", "trade", "padhai", "b tech", "polytechnic"],
        "admission": ["admission", "lena", "review", "good", "best", "option", "acha", "sahi", "worth", "placement", "rating"],
        "director_chairman": ["director", "chairman", "sanchalak", "pramukh", "head", "malik", "founder", "management", "adhyaksh", "vartman", "current", "present", "निदेशक", "अध्यक्ष", "संचालक", "प्रमुख", "डायरेक्टर", "चेयरमैन"]
    }
    
    @classmethod
    def _build_map(cls):
        if cls._qa_map:
            return
        
        for idx, entry in enumerate(PREDEFINED_QA):
            answer = entry["answer"]
            for question in entry["questions"]:
                cls._qa_map[question.lower()] = answer
                cls._all_questions.append(question.lower())
                
                words = question.lower().split()
                for word in words:
                    if len(word) > 2:
                        if word not in cls._keyword_map:
                            cls._keyword_map[word] = []
                        if idx not in cls._keyword_map[word]:
                            cls._keyword_map[word].append(idx)
    
    @classmethod
    def _normalize_text(cls, text: str) -> str:
        text = text.translate(str.maketrans('', '', string.punctuation))
        text = ' '.join(text.split())
        return text.lower()
    
    @classmethod
    def _get_keywords_from_text(cls, text: str) -> list:
        stop_words = {
            'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been',
            'have', 'has', 'had', 'do', 'does', 'did', 'can', 'could',
            'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him',
            'her', 'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their',
            'kya', 'hai', 'hain', 'ho', 'tha', 'the', 'thi', 'mein',
            'se', 'ka', 'ki', 'ke', 'ko', 'par', 'pe', 'toh', 'bhi',
            'aur', 'ya', 'fir', 'ab', 'tab', 'jab', 'kab', 'kaise',
            'kahan', 'kyun', 'kisne', 'kis', 'kaun', 'about', 'tell', 'batao'
        }
        
        words = cls._normalize_text(text).split()
        keywords = []
        for word in words:
            if word not in stop_words and len(word) > 2:
                keywords.append(word)
        return keywords
    
    @classmethod
    def find_match(cls, user_input: str) -> str | None:
        cls._build_map()
        
        user_lower = cls._normalize_text(user_input)
        
        # Strategy 1: Exact match
        if user_lower in cls._qa_map:
            print(f"[PREDEFINED] Exact match")
            return cls._qa_map[user_lower]
        
        # Strategy 2: Fuzzy match
        matches = get_close_matches(user_lower, cls._all_questions, n=1, cutoff=0.55)
        if matches:
            print(f"[PREDEFINED] Fuzzy match: '{matches[0]}'")
            return cls._qa_map[matches[0]]
        
        # Strategy 3: Keyword category match
        keywords = cls._get_keywords_from_text(user_lower)
        category_scores = {}
        
        for category, cat_keywords in cls._category_keywords.items():
            score = 0
            for kw in keywords:
                for cat_kw in cat_keywords:
                    if cat_kw in kw or kw in cat_kw:
                        score += 1
                    elif len(kw) > 3 and len(cat_kw) > 3:
                        if (kw[:3] == cat_kw[:3]) or (kw[-3:] == cat_kw[-3:]):
                            score += 0.5
            if score > 0:
                category_scores[category] = score
        
        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            if category_scores[best_category] >= 1:
                category_to_index = {
                    "creator": 0, "name": 1, "college": 2, "guide": 3,
                    "abilities": 4, "how_are": 5, "joke": 6, "satpuda_info": 7,
                    "cse_dept": 8, "branches": 9, "admission": 10, "director_chairman": 11
                }
                if best_category in category_to_index:
                    print(f"[PREDEFINED] Category match: '{best_category}'")
                    return PREDEFINED_QA[category_to_index[best_category]]["answer"]
        
        # Strategy 4: Partial phrase matching
        for question in cls._all_questions:
            q_words = set(question.split())
            u_words = set(user_lower.split())
            intersection = q_words & u_words
            union = q_words | u_words
            
            if len(intersection) >= 2 and len(union) > 0:
                similarity = len(intersection) / len(union)
                if similarity > 0.35:
                    print(f"[PREDEFINED] Partial match: {similarity:.2f}")
                    return cls._qa_map[question]
        
        return None


# ============================================================
#  AUTO-CORRECTION ENGINE
# ============================================================
class AutoCorrector:
    correction_dict = {
        "weather": ["whether", "wheather", "weathr", "wether"],
        "today": ["to day", "toda", "todai", "2day"],
        "news": ["new", "nows", "nuse"],
        "price": ["prize", "prise", "prics"],
        "stock": ["stalk", "stok", "stcok"],
        "market": ["markit", "marcket", "marget"],
        "cricket": ["crickt", "crikit", "crecket"],
        "score": ["scor", "scroe", "scorre"],
        "bitcoin": ["bit coin", "bitcoyn", "btc"],
        "jarvis": ["jarvis", "jarves", "jarwis", "jarbis", "jarwish", "jarbis", "jarvez", "charvis", "garvis", "jarwash"],
        "satpuda": ["satpura", "satpuraa", "satpuda", "sathpuda", "satpudda", "satpudaa"],
        "balaghat": ["balaghat", "balagat", "balaghaat", "balaghaat", "balagat"],
        "remember": ["remembr", "rember", "rememba", "rimembar", "yaad rakho"],
        "forget": ["forgt", "forgit", "bhool jao", "bhul jao"],
        "reminder": ["remindr", "reminda", "riminder"],
        "calculate": ["calculet", "calkulate", "calclate", "kalkulate"],
        "youtube": ["you tube", "u tube", "youtub", "yutube"],
        "google": ["gogle", "googel", "googal", "gugal"],
        "whatsapp": ["whats app", "watsapp", "whatsap", "watsap"],
        "मौसम": ["mausam", "mousam", "mausm"],
        "खबर": ["khabar", "khabr", "khabar"],
        "आज": ["aaj", "aj", "aaz"],
        "कीमत": ["keemat", "kimat", "keemath"],
        "बनाया": ["banaya", "bnaya", "banaya", "banayaa"],
        "कॉलेज": ["college", "colage", "kallege", "collage", "collej"],
        "नाम": ["naam", "nam", "naaam"],
        "डायरेक्टर": ["director", "dairectar", "dairector"],
        "चेयरमैन": ["chairman", "cheerman", "chairmen"],
    }
    
    @staticmethod
    def correct_text(text: str) -> str:
        original_text = text
        corrected = text.lower()
        
        for correct_word, wrong_variants in AutoCorrector.correction_dict.items():
            for wrong in wrong_variants:
                if wrong in corrected:
                    corrected = corrected.replace(wrong, correct_word)
        
        corrected = re.sub(r'\s+', ' ', corrected).strip()
        corrected = corrected.replace("  ", " ")
        
        if corrected != original_text.lower():
            print(f"[AUTO-CORRECT] '{original_text}' → '{corrected}'")
        
        return corrected


# ============================================================
#  REAL-TIME WEB SEARCH ENGINE (Tavily)
# ============================================================
class WebSearch:
    _client = None

    @classmethod
    def _get_client(cls):
        if cls._client is None and TAVILY_API_KEY and TAVILY_API_KEY != " ":
            cls._client = TavilyClient(api_key=TAVILY_API_KEY)
        return cls._client

    @staticmethod
    def needs_search(text: str) -> bool:
        time_keywords = [
            "today", "now", "current", "latest", "breaking", "just now",
            "this week", "this month", "yesterday", "tomorrow",
            "price", "weather", "news", "stock", "crypto", "bitcoin",
            "election", "score", "result", "update", "recent"
        ]
        
        questions = [
            "who is", "what is", "when did", "where is", "how much",
            "tell me about", "what's happening", "what happened",
            "can you find", "search for", "look up", "find out"
        ]
        
        hindi_keywords = [
            "आज", "अभी", "ताजा", "नवीनतम", "कल", "परसों",
            "मौसम", "खबर", "समाचार", "कीमत", "भाव", "दाम",
            "स्कोर", "परिणाम", "चुनाव", "क्रिकेट", "शेयर बाजार"
        ]
        
        lower = text.lower()
        
        if any(k in lower for k in time_keywords + questions):
            return True
        if any(k in text for k in hindi_keywords):
            return True
        
        current_year = datetime.now().year
        years = [str(current_year), str(current_year-1), "2024", "2025", "2026"]
        if any(year in text for year in years):
            return True
            
        return False

    @staticmethod
    def search(query: str) -> dict:
        if not TAVILY_API_KEY or TAVILY_API_KEY == " ":
            return {"error": "Tavily API key not configured"}
        
        try:
            client = WebSearch._get_client()
            if not client:
                return {"error": "Tavily client initialization failed"}
            
            result = client.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                include_answer=True,
                include_raw_content=False
            )
            
            has_results = bool(result.get("answer") or result.get("results"))
            
            return {
                "success": True,
                "has_results": has_results,
                "answer": result.get("answer", ""),
                "results": result.get("results", []),
                "query": query,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
            }
            
        except Exception as e:
            print(f"[TAVILY ERROR]: {e}")
            return {"error": str(e), "has_results": False}


# ============================================================
#  AI BRAIN WITH LIVE WEB SEARCH INTEGRATION
# ============================================================
class AIEngine:
    def __init__(self):
        self.client = None
        self.is_connected = False
        self.chat_history = []
        self.conversation_id = str(uuid.uuid4())
        self.knowledge_base = []
        
        self.system_prompt = f"""You are {ASSISTANT_NAME}, an AI assistant built by CSE B.Tech 2022 batch students of Satpuda College of Engineering and Polytechnic, Balaghat.

⚡ CURRENT DATE: {datetime.now().strftime('%B %d, %Y')}
🌐 YOU HAVE LIVE WEB SEARCH
🧠 YOU HAVE MEMORY

YOUR IDENTITY:
- Created by: Ankush Nandagouli, Himanshu Patle, Dewang Malewar, Kunal Raut, Rohit Bhajipale, Shikhar Bisen, Anand Gautam, Nehaal Choudhary
- Guides: Dr. Amit Shukla and Mr. Ajay Garg
- College: Satpuda College of Engineering and Polytechnic, Balaghat, MP

LANGUAGE RULES:
- English input → English response
- Hindi input → Hindi response in Devanagari
- Never mix languages unless user does

RESPONSE STYLE:
- Direct, confident, helpful
- 1-3 sentences maximum
- No markdown, no asterisks
- Be honest when you don't know
"""

    def boot(self):
        try:
            if OPENROUTER_API_KEY in (" ", ""):
                print("\n❌ ERROR: Please configure your OpenRouter API key\n")
                return False
            
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=OPENROUTER_API_KEY,
                default_headers={
                    "HTTP-Referer": "https://jarvis-assistant.local",
                    "X-Title": "Jarvis AI - SCOEP Balaghat"
                }
            )
            
            test_response = self.client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=5,
                timeout=10
            )
            
            self.is_connected = True
            print(f"✅ Connected to {MODEL}")
            return True
            
        except Exception as e:
            print(f"❌ Boot error: {e}")
            return False

    def get_answer(self, text: str) -> str:
        if not self.is_connected:
            return "I'm offline. Please check your API configuration."
        
        try:
            corrected_text = AutoCorrector.correct_text(text)
            if corrected_text != text:
                print(f"[CORRECTED] Original: {text} → Corrected: {corrected_text}")
            
            # Check memory commands
            memory_response = MemoryCommandProcessor.process(corrected_text)
            if memory_response:
                self.chat_history.append({"role": "user", "content": corrected_text})
                self.chat_history.append({"role": "assistant", "content": memory_response})
                return memory_response
            
            # Check smart actions
            smart_response = SmartActions.process(corrected_text)
            if smart_response:
                self.chat_history.append({"role": "user", "content": corrected_text})
                self.chat_history.append({"role": "assistant", "content": smart_response})
                return smart_response
            
            # Check reminders
            reminder_response = ReminderSystem.process(corrected_text)
            if reminder_response:
                self.chat_history.append({"role": "user", "content": corrected_text})
                self.chat_history.append({"role": "assistant", "content": reminder_response})
                return reminder_response
            
            # Check predefined knowledge
            predefined_answer = PredefinedKnowledge.find_match(corrected_text)
            if predefined_answer:
                self.chat_history.append({"role": "user", "content": corrected_text})
                self.chat_history.append({"role": "assistant", "content": predefined_answer})
                return predefined_answer
            
            # Check custom responses
            custom_response = MemoryManager.get_custom_response(corrected_text)
            if custom_response:
                self.chat_history.append({"role": "user", "content": corrected_text})
                self.chat_history.append({"role": "assistant", "content": custom_response})
                return custom_response
            
            user_content = corrected_text
            search_performed = False
            
            user_name = MemoryManager.get_user_name()
            if user_name:
                user_content = f"[User: {user_name}] {corrected_text}"
            
            if WebSearch.needs_search(corrected_text):
                print(f"🔍 Searching web for: {corrected_text[:50]}...")
                search_result = WebSearch.search(corrected_text)
                
                if search_result.get("success"):
                    if not search_result.get("has_results"):
                        return "I couldn't find any information about that. Could you please ask something else?"
                    
                    context_parts = []
                    
                    if search_result.get("answer"):
                        context_parts.append(f"LIVE DATA: {search_result['answer']}")
                    
                    if search_result.get("results"):
                        context_parts.append("\nFROM SOURCES:")
                        for i, result in enumerate(search_result['results'][:3], 1):
                            title = result.get('title', 'Source')
                            content = result.get('content', '')[:250]
                            context_parts.append(f"{i}. {title}: {content}")
                    
                    if context_parts:
                        user_content = f"""
[LIVE WEB SEARCH - {datetime.now().strftime('%I:%M %p UTC')}]
User asked: {corrected_text}

SEARCH RESULTS:
{chr(10).join(context_parts)}

INSTRUCTIONS: Use this live information to answer naturally. Don't mention that you searched. Just give the answer.
"""
                        print(f"✅ Found {len(search_result.get('results', []))} sources")
                        search_performed = True

            self.chat_history.append({"role": "user", "content": user_content})
            
            memory_context = ""
            if user_name:
                memory_context = f"The user's name is {user_name}. "
            
            messages = [
                {"role": "system", "content": self.system_prompt + "\n" + memory_context}
            ] + self.chat_history[-25:]

            resp = self.client.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_tokens=300,
                temperature=0.7,
                top_p=0.9
            )
            
            answer = resp.choices[0].message.content.strip()
            answer = re.sub(r'\*+', '', answer)
            answer = re.sub(r'#+', '', answer)
            answer = re.sub(r'\[.*?\]', '', answer)
            answer = re.sub(r'https?://\S+', '', answer)
            
            if not answer or len(answer) < 5:
                if search_performed:
                    answer = "I found some information but couldn't provide a clear answer. Could you rephrase your question?"
                else:
                    answer = "I don't have enough information to answer that. Could you ask something else?"
            
            self.chat_history.append({"role": "assistant", "content": answer})
            
            if len(self.chat_history) > 50:
                self.chat_history = self.chat_history[-50:]
            
            return answer
            
        except Exception as e:
            err = str(e)
            print(f"❌ API Error: {err}")
            
            if "429" in err:
                return "Rate limit reached. Please wait a moment and try again."
            if "401" in err or "403" in err:
                return "API key issue. Please check your OpenRouter configuration."
            return "I'm having trouble processing that right now. Could you please try asking something else?"

    def reset(self):
        self.chat_history = []
        self.knowledge_base = []


# ============================================================
#  VOICE ENGINE
# ============================================================
class VoiceEngine:
    _stop_flag = False
    _initialized = False

    @staticmethod
    def is_hindi(text: str) -> bool:
        return bool(re.search(r'[\u0900-\u097F]', text))

    @staticmethod
    def stop():
        VoiceEngine._stop_flag = True
        try:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except:
            pass
        VoiceEngine._initialized = False

    @staticmethod
    def speak(text: str):
        VoiceEngine._stop_flag = False
        
        if VoiceEngine.is_hindi(text):
            voice = "hi-IN-MadhurNeural"
        else:
            voice = "en-IN-PrabhatNeural"
        
        filename = f"jarvis_speech_{uuid.uuid4().hex}.mp3"
        
        try:
            si = None
            if os.name == "nt":
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            result = subprocess.run(
                ["edge-tts", "--voice", voice, "--text", text,
                 "--rate", "+10%", "--write-media", filename],
                capture_output=True,
                text=True,
                startupinfo=si
            )
            
            if result.returncode != 0:
                print(f"Voice error: {result.stderr}")
                return
            
            if VoiceEngine._stop_flag:
                if os.path.exists(filename):
                    os.remove(filename)
                return
            
            if not VoiceEngine._initialized:
                pygame.mixer.init()
                VoiceEngine._initialized = True
            else:
                pygame.mixer.quit()
                pygame.mixer.init()
            
            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                if VoiceEngine._stop_flag:
                    pygame.mixer.music.stop()
                    break
                pygame.time.Clock().tick(15)
            
            pygame.mixer.music.unload()
            
        except FileNotFoundError:
            print("edge-tts not installed. Run: pip install edge-tts")
        except Exception as e:
            print(f"Audio error: {e}")
        finally:
            time.sleep(0.05)
            try:
                if os.path.exists(filename):
                    os.remove(filename)
            except:
                pass


# ============================================================
#  ANIMATED VISUALIZER - Jarvis Orb
# ============================================================
class JarvisOrb(tk.Canvas):
    STATES = {
        "idle":      {"color": "#00ffcc", "rings": 2, "speed": 0.012, "amp": 4},
        "listening": {"color": "#ff4757", "rings": 4, "speed": 0.05,  "amp": 12},
        "thinking":  {"color": "#ffa502", "rings": 3, "speed": 0.07,  "amp": 8},
        "searching": {"color": "#a29bfe", "rings": 5, "speed": 0.09,  "amp": 14},
        "speaking":  {"color": "#1e90ff", "rings": 4, "speed": 0.055, "amp": 10},
        "offline":   {"color": "#444466", "rings": 1, "speed": 0.008, "amp": 2},
        "remembering": {"color": "#9b59b6", "rings": 3, "speed": 0.06, "amp": 10},
    }

    def __init__(self, parent, size=210, **kw):
        super().__init__(parent, width=size, height=size,
                         bg="#0a0a0f", highlightthickness=0, **kw)
        self.size = size
        self.cx = size // 2
        self.cy = size // 2
        self.state = "idle"
        self.angle = 0.0
        self.dots = [{"a": i * (360 / 10), "offset": i * 0.6} for i in range(10)]
        self._tick()

    def set_state(self, s):
        self.state = s if s in self.STATES else "idle"

    @staticmethod
    def _hex_rgb(h):
        h = h.lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    @staticmethod
    def _dim(h, f):
        r, g, b = JarvisOrb._hex_rgb(h)
        return f"#{int(r*f):02x}{int(g*f):02x}{int(b*f):02x}"

    def _tick(self):
        self.delete("all")
        cfg = self.STATES[self.state]
        col = cfg["color"]
        amp = cfg["amp"]
        spd = cfg["speed"]
        rings = cfg["rings"]
        self.angle = (self.angle + spd) % (2 * math.pi)
        t = self.angle

        for i in range(5):
            f = 0.04 + i * 0.015
            rs = self.cx - 2 - i * 6
            c = self._dim(col, f)
            self.create_oval(self.cx-rs, self.cy-rs,
                             self.cx+rs, self.cy+rs,
                             fill=c, outline="")

        for i in range(rings, 0, -1):
            pulse = math.sin(t + i * 1.1) * amp
            r_ring = 58 + i * 18 + pulse
            c = self._dim(col, 0.4)
            self.create_oval(self.cx - r_ring, self.cy - r_ring,
                             self.cx + r_ring, self.cy + r_ring,
                             outline=c, width=2)

        for d in self.dots:
            d["a"] = (d["a"] + spd * 28) % 360
            rad = math.radians(d["a"])
            dist = 48 + math.sin(t * 1.5 + d["offset"]) * 9
            px = self.cx + math.cos(rad) * dist
            py = self.cy + math.sin(rad) * dist
            ps = 2.5 + math.sin(t + d["offset"]) * 1.2
            self.create_oval(px-ps, py-ps, px+ps, py+ps, fill=col, outline="")

        for layer in range(28, 0, -3):
            f = layer / 28
            rc = 30 * f
            c = self._dim(col, f * 0.85)
            self.create_oval(self.cx-rc, self.cy-rc,
                             self.cx+rc, self.cy+rc,
                             fill=c, outline="")

        for angle_offset in [0, 90, 180, 270]:
            rad = math.radians(angle_offset + t * 10)
            x1 = self.cx + math.cos(rad) * 33
            y1 = self.cy + math.sin(rad) * 33
            x2 = self.cx + math.cos(rad) * 52
            y2 = self.cy + math.sin(rad) * 52
            self.create_line(x1, y1, x2, y2, fill=col, width=1)

        labels = {"idle": "READY", "listening": "LISTENING",
                  "thinking": "THINKING", "searching": "SEARCHING WEB",
                  "speaking": "SPEAKING", "offline": "OFFLINE",
                  "remembering": "REMEMBERING"}
        self.create_text(self.cx, self.cy + 62, text=labels.get(self.state, ""),
                         fill=col, font=("Courier", 9, "bold"))

        self.after(28, self._tick)


# ============================================================
#  MAIN GUI APPLICATION
# ============================================================
class JarvisGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        MemoryManager.initialize()
        ReminderSystem.initialize()
        
        self.ai = AIEngine()
        self.is_speaking = False
        self.wake_running = False
        self.is_processing = False
        self.mic_listening = False

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")
        self.configure(fg_color="#0a0a0f")
        self.title(f"JARVIS AI - SCOEP Balaghat | CSE B.Tech 2022 | Smart Assistant with Memory")
        self.geometry("1100x820")
        self.resizable(True, True)
        self._build_ui()
        
        self.after(1500, self._auto_enable_wake)
        self.after(700, self._start_boot)

    def _build_ui(self):
        # Top bar
        top = ctk.CTkFrame(self, fg_color="#0c0c18", corner_radius=0, height=65)
        top.pack(fill="x")
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="🤖  J A R V I S  A I  🧠",
                     font=("Courier", 24, "bold"),
                     text_color="#00ffcc").pack(side="left", padx=20, pady=10)

        self.status_lbl = ctk.CTkLabel(top, text="● INITIALIZING",
                                       font=("Courier", 11),
                                       text_color="#e1b12c")
        self.status_lbl.pack(side="left", padx=10)

        memory_badge = ctk.CTkFrame(top, fg_color="#9b59b6", corner_radius=10, height=25, width=120)
        memory_badge.pack(side="right", padx=5, pady=10)
        memory_badge.pack_propagate(False)
        ctk.CTkLabel(memory_badge, text="🧠 MEMORY ACTIVE",
                     font=("Courier", 9, "bold"),
                     text_color="white").pack(expand=True)

        college_badge = ctk.CTkFrame(top, fg_color="#1a1a3e", corner_radius=10, height=25, width=220)
        college_badge.pack(side="right", padx=15, pady=10)
        college_badge.pack_propagate(False)
        ctk.CTkLabel(college_badge, text="🎓 SCOEP Balaghat · CSE 2022",
                     font=("Courier", 9, "bold"),
                     text_color="#a29bfe").pack(expand=True)

        # Body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # Left panel
        left = ctk.CTkFrame(body, fg_color="#0c0c18", width=250, corner_radius=0)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        self.orb = JarvisOrb(left, size=210)
        self.orb.pack(pady=(25, 10))

        def create_btn(parent, text, color, hover, cmd, border="#00ffcc"):
            return ctk.CTkButton(
                parent, text=text, width=180, height=48,
                font=("Courier", 11, "bold"),
                fg_color=color, hover_color=hover,
                border_color=border, border_width=1,
                command=cmd
            )

        self.wake_btn = create_btn(left, "🎙 WAKE WORD\n[ OFF ]",
                                   "#111128", "#1a1a38", self.toggle_wake)
        self.wake_btn.pack(pady=6)

        self.mic_btn = create_btn(left, "🎤  SPEAK",
                                  "#0d2d4a", "#1a4a6e", self.click_mic)
        self.mic_btn.pack(pady=6)

        self.stop_btn = create_btn(left, "⛔  STOP",
                                   "#3a0000", "#5a0000", self.stop_speaking, border="#ff4757")
        self.stop_btn.pack(pady=6)

        self.clear_btn = create_btn(left, "🗑  CLEAR CHAT",
                                    "#111128", "#1a1a38", self.clear_chat, border="#333366")
        self.clear_btn.pack(pady=6)
        
        self.memory_btn = ctk.CTkButton(
            left, text="🧠 SHOW MEMORY", width=180, height=48,
            font=("Courier", 11, "bold"),
            fg_color="#2c1654", hover_color="#4a1a7a",
            border_color="#9b59b6", border_width=1,
            command=self.show_memory
        )
        self.memory_btn.pack(pady=6)

        info_text = f'''🔊 Wake word AUTO-ENABLED
   Say "{WAKE_WORD.upper()}" for hands-free
🧠 Memory: "remember that..."
📋 Reminders: "remind me in 5 min"
🧮 Calc: "calculate 15*4"
🌐 Web: "search for..."
🎓 SCOEP, Balaghat, MP
🇮🇳 Hindi & English support
🎤 Long sentence support (20 sec)'''
        ctk.CTkLabel(left, text=info_text,
                     font=("Courier", 9), text_color="#333366",
                     justify="center").pack(pady=(20, 0))

        # Right panel - Chat
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)

        self.chat_box = ctk.CTkScrollableFrame(
            right, fg_color="#06060e",
            scrollbar_button_color="#1a1a30"
        )
        self.chat_box.pack(fill="both", expand=True, padx=12, pady=(12, 6))

        self.log("System", "✨ Welcome to Jarvis AI - SCOEP Balaghat!")
        self.log("System", "🎓 Built by CSE B.Tech Batch 2022 students")
        self.log("System", "👨‍🏫 Guided by Dr. Amit Shukla & Mr. Ajay Garg")
        self.log("System", "🧠 I have memory! Say 'my name is...' or 'remember that...'")
        self.log("System", "📋 Try: 'remind me in 5 minutes to check email'")
        self.log("System", "🧮 Try: 'calculate 156 * 23' or 'what is 100 km in miles'")
        self.log("System", "🌐 Try: 'search for latest AI news' or 'open youtube'")
        self.log("System", "🇮🇳 Hindi mein bhi baat kar sakte hain!")
        self.log("System", "🎤 Long sentences supported - I'll listen for up to 20 seconds!")

        # Input area
        input_frame = ctk.CTkFrame(right, fg_color="transparent")
        input_frame.pack(fill="x", padx=12, pady=12)

        self.text_input = ctk.CTkEntry(
            input_frame, height=55, font=("Courier", 14),
            fg_color="#0c0c1a", border_color="#1a1a3e", border_width=2,
            placeholder_text="Ask anything! Try: 'remind me...', 'calculate...', 'open...'"
        )
        self.text_input.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.text_input.bind("<Return>", lambda e: self.send_text())

        ctk.CTkButton(
            input_frame, text="SEND ▶", width=100, height=55,
            font=("Courier", 13, "bold"),
            fg_color="#001a10", hover_color="#002a18",
            border_color="#00ffcc", border_width=1,
            command=self.send_text
        ).pack(side="left")

    def _auto_enable_wake(self):
        if not self.wake_running:
            self.wake_running = True
            self.wake_btn.configure(
                text=f"🎙 WAKE WORD\n[ {WAKE_WORD.upper()} — ON ]",
                fg_color="#002a18", border_color="#00ffcc"
            )
            self.log("System", f'🔊 Wake word AUTO-ENABLED — say "{WAKE_WORD}" to activate.')
            threading.Thread(target=self._wake_loop_optimized, daemon=True).start()

    def _status(self, text, color="#00ffcc"):
        self.status_lbl.configure(text=f"● {text}", text_color=color)

    def _viz(self, state):
        self.orb.set_state(state)

    def log(self, sender, text):
        frame = ctk.CTkFrame(self.chat_box, fg_color="transparent")
        frame.pack(fill="x", padx=6, pady=4)

        if sender == "You":
            col, icon, bg = "#c8d6e5", "👤", "#10101c"
        elif sender == ASSISTANT_NAME:
            col, icon, bg = "#00ffcc", "🤖", "#06101a"
        elif sender == "Memory":
            col, icon, bg = "#d4a5ff", "🧠", "#1a0a2e"
        else:
            col, icon, bg = "#e1b12c", "⚙", "#0e0e08"

        ctk.CTkLabel(frame, text=f"{icon}  {sender}",
                     font=("Courier", 11, "bold"),
                     text_color=col, justify="left").pack(anchor="w", padx=6)

        ctk.CTkLabel(frame, text=text,
                     font=("Courier", 13),
                     text_color=col, wraplength=750,
                     justify="left", fg_color=bg,
                     corner_radius=8).pack(anchor="w", padx=6, pady=(2, 0), fill="x")

        self.chat_box._parent_canvas.yview_moveto(1.0)

    def _start_boot(self):
        self.log("System", "🚀 Initializing Jarvis with memory and web search...")
        threading.Thread(target=self._boot, daemon=True).start()

    def _boot(self):
        if self.ai.boot():
            self._status("ONLINE · Ready", "#00ffcc")
            self._viz("idle")
            self.log("System", f"✅ Jarvis is online with MEMORY!")
            self.log("System", f"🧠 Model: {MODEL}")
            self.log("System", f"📚 Predefined knowledge loaded: {len(PREDEFINED_QA)} topics")
            self.log("System", f"💾 Memory file: {MEMORY_FILE}")
            self.log("System", f"📋 Reminders file: {REMINDERS_FILE}")
            self.log("System", f"🌐 Tavily search active")
            self.log("System", f"🔧 Auto-correction active")
            self.log("System", f"🎤 Voice: English (PrabhatNeural) / Hindi (MadhurNeural)")
            self.log("System", f"🎤 Listening: 15s wait time, 20s phrase limit")
            
            user_name = MemoryManager.get_user_name()
            if user_name:
                greeting = f"Welcome back, {user_name}! Jarvis is online and ready to assist you."
            else:
                greeting = "Jarvis online. I am ready to assist you."
            
            threading.Thread(target=lambda: VoiceEngine.speak(greeting), daemon=True).start()
        else:
            self._status("OFFLINE — Configure API Keys", "#ff4444")
            self._viz("offline")
            self.log("System", "❌ Connection failed. Please configure your API keys in the code.")

    def send_text(self):
        if self.is_processing:
            self.log("System", "⏳ Please wait, I'm still processing...")
            return

        txt = self.text_input.get().strip()
        if not txt:
            return

        self.text_input.delete(0, "end")
        self.log("You", txt)
        threading.Thread(target=self._process, args=(txt,), daemon=True).start()

    def _process(self, text):
        if self.is_processing:
            return

        self.is_processing = True
        self._lock(True)

        if any(word in text.lower() for word in ["remember", "forget", "my name", "memory"]):
            self._viz("remembering")
            self._status("REMEMBERING...", "#9b59b6")
        elif WebSearch.needs_search(text):
            self._viz("searching")
            self._status("SEARCHING WEB...", "#a29bfe")
            self.log("System", "🔍 Searching the web for live information...")
        else:
            self._viz("thinking")
            self._status("THINKING...", "#ffa502")

        answer = self.ai.get_answer(text)
        self.log(ASSISTANT_NAME, answer)

        self._viz("speaking")
        self._status("SPEAKING...", "#1e90ff")
        self.is_speaking = True
        VoiceEngine.speak(answer)
        self.is_speaking = False

        self._viz("idle")
        self._status("ONLINE · Ready", "#00ffcc")
        self._lock(False)
        self.is_processing = False

    def _lock(self, lock: bool):
        state = "disabled" if lock else "normal"
        self.text_input.configure(state=state)

    def show_memory(self):
        all_memories = MemoryManager.get_all_remembered()
        name = all_memories.get("user_name", "Unknown")
        facts = all_memories.get("remembered_facts", [])
        prefs = all_memories.get("user_preferences", {})
        custom = all_memories.get("custom_responses", {})
        
        self.log("Memory", "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        self.log("Memory", f"🧠 MEMORY CONTENTS:")
        self.log("Memory", f"👤 User Name: {name if name else 'Not set'}")
        
        if prefs:
            self.log("Memory", f"⭐ Preferences: {json.dumps(prefs, ensure_ascii=False)}")
        
        if facts:
            self.log("Memory", f"📝 Remembered Facts ({len(facts)}):")
            for fact in facts[-10:]:
                self.log("Memory", f"   • {fact['key']}: {fact['value']}")
        
        if custom:
            self.log("Memory", f"🎓 Custom Responses ({len(custom)}):")
            for trigger, response in list(custom.items())[:5]:
                self.log("Memory", f"   • '{trigger}' → '{response[:30]}...'")
        
        self.log("Memory", f"🕐 Last Updated: {all_memories.get('last_updated', 'Unknown')}")
        self.log("Memory", "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    def click_mic(self):
        if self.is_processing:
            self.log("System", "Please wait, I'm still processing.")
            return
        if self.mic_listening:
            self.log("System", "Already listening...")
            return
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self, wake_mode=False):
        if self.is_processing:
            return

        self.mic_listening = True
        r = sr.Recognizer()
        r.energy_threshold = 300
        r.dynamic_energy_threshold = True
        r.pause_threshold = 1.8  # Increased - 1.8 seconds pause before considering speech ended

        try:
            with sr.Microphone() as src:
                if not wake_mode:
                    self.mic_btn.configure(text="🔴  LISTENING...", fg_color="#5a0000")
                    self._viz("listening")
                    self._status("LISTENING...", "#ff4757")
                    self.log("System", "🎤 Listening... speak your complete sentence now. I'll wait up to 20 seconds!")

                r.adjust_for_ambient_noise(src, duration=0.5)
                
                # ================================================
                #  EXTENDED TIMEOUTS FOR COMPLETE SENTENCES
                # ================================================
                timeout = 20  # Wait up to 20 seconds for you to start speaking
                phrase_time_limit = 25  # Allow up to 25 seconds of continuous speech
                
                print(f"[LISTEN] Waiting for speech... (timeout={timeout}s, phrase_limit={phrase_time_limit}s, pause_threshold={r.pause_threshold}s)")
                
                audio = r.listen(src, timeout=timeout, phrase_time_limit=phrase_time_limit)

                if not wake_mode:
                    self._viz("thinking")
                    self._status("PROCESSING...", "#ffa502")
                    self.mic_btn.configure(text="⏳  PROCESSING...", fg_color="#4a3000")

                try:
                    text = r.recognize_google(audio, language="hi-IN,en-IN")
                    print(f"[RECOGNIZED] Full text: '{text}' (Length: {len(text)} chars)")
                    
                    corrected_text = AutoCorrector.correct_text(text)
                    if corrected_text != text:
                        self.log("System", f"🔧 Auto-corrected: '{text}' → '{corrected_text}'")
                    
                except sr.UnknownValueError:
                    if not wake_mode:
                        self.log("System", "❌ Could not understand. Please speak clearly and try again.")
                    self.mic_listening = False
                    return
                except sr.RequestError as e:
                    if not wake_mode:
                        self.log("System", f"❌ Network error. Please check your connection.")
                    self.mic_listening = False
                    return

                if wake_mode:
                    if WAKE_WORD.lower() in corrected_text.lower() and not self.is_speaking and not self.is_processing:
                        self.log("System", f'🔊 Wake word "{WAKE_WORD}" detected!')
                        self.mic_listening = False
                        self._listen(wake_mode=False)
                    return

                self.log("You", corrected_text)
                self._process(corrected_text)

        except sr.WaitTimeoutError:
            if not wake_mode:
                self.log("System", "⏰ No speech detected within 20 seconds. Try again.")
        except Exception as e:
            if not wake_mode:
                self.log("System", f"❌ Mic error: {str(e)[:80]}")
        finally:
            if not wake_mode:
                self.mic_btn.configure(text="🎤  SPEAK", fg_color="#0d2d4a")
                if not self.is_speaking and not self.is_processing:
                    self._viz("idle")
                    self._status("ONLINE · Ready", "#00ffcc")
            self.mic_listening = False

    def toggle_wake(self):
        if not self.wake_running:
            self.wake_running = True
            self.wake_btn.configure(
                text=f"🎙 WAKE WORD\n[ {WAKE_WORD.upper()} — ON ]",
                fg_color="#002a18", border_color="#00ffcc"
            )
            self.log("System", f'🔊 Wake word ON — say "{WAKE_WORD}" to activate microphone automatically.')
            threading.Thread(target=self._wake_loop_optimized, daemon=True).start()
        else:
            self.wake_running = False
            self.wake_btn.configure(
                text="🎙 WAKE WORD\n[ OFF ]",
                fg_color="#111128", border_color="#00ffcc"
            )
            self.log("System", "Wake word OFF.")

    def _wake_loop_optimized(self):
        r = sr.Recognizer()
        r.energy_threshold = 200
        r.dynamic_energy_threshold = True
        r.pause_threshold = 0.5
        
        wake_variations = [
            WAKE_WORD.lower(),
            WAKE_WORD.capitalize(),
            WAKE_WORD.upper(),
            f"hey {WAKE_WORD}".lower(),
            f"okay {WAKE_WORD}".lower(),
            f"hello {WAKE_WORD}".lower(),
            f"hi {WAKE_WORD}".lower(),
            f"{WAKE_WORD} ji".lower(),
        ]
        
        jarvis_misheard = ["jarvis", "jarves", "jarwis", "jarbis", "jarwish", "jarvez", "charvis", "garvis", "jarwash", "jarbish"]
        
        print(f"[WAKE] Wake word detection started (optimized mode)")
        
        while self.wake_running:
            try:
                with sr.Microphone() as src:
                    r.adjust_for_ambient_noise(src, duration=0.15)
                    audio = r.listen(src, timeout=2.0, phrase_time_limit=2.5)
                    
                    try:
                        text = r.recognize_google(audio, language="en-IN,hi-IN", show_all=False)
                        
                        if text and len(text) > 1:
                            text_lower = text.lower().strip()
                            words = text_lower.split()
                            
                            wake_detected = False
                            
                            for pattern in wake_variations:
                                if pattern in text_lower:
                                    wake_detected = True
                                    print(f"[WAKE] Pattern match: '{pattern}' in '{text}'")
                                    break
                            
                            if not wake_detected:
                                for word in words:
                                    clean_word = word.strip('.,!?;:')
                                    if clean_word == WAKE_WORD.lower():
                                        wake_detected = True
                                        break
                                    if clean_word in jarvis_misheard:
                                        print(f"[WAKE] Misheard match: '{clean_word}' → '{WAKE_WORD}'")
                                        wake_detected = True
                                        break
                                    if WAKE_WORD.lower() in clean_word:
                                        wake_detected = True
                                        break
                            
                            if wake_detected:
                                if not self.is_speaking and not self.is_processing and not self.mic_listening:
                                    self.log("System", f'🎯 Wake word detected! "{text}" → Activating...')
                                    self.after(5, lambda: threading.Thread(target=self._listen, args=(False,), daemon=True).start())
                                    time.sleep(0.4)
                                    
                    except sr.UnknownValueError:
                        pass
                    except sr.RequestError:
                        pass
                    except Exception:
                        pass
                        
            except sr.WaitTimeoutError:
                pass
            except Exception:
                pass
            
            time.sleep(0.02)

    def stop_speaking(self):
        VoiceEngine.stop()
        self.is_speaking = False
        self._viz("idle")
        self._status("ONLINE · Ready", "#00ffcc")
        self._lock(False)
        self.is_processing = False
        self.mic_listening = False
        self.log("System", "⏹️ Stopped.")

    def clear_chat(self):
        for w in self.chat_box.winfo_children():
            w.destroy()
        self.ai.reset()
        self.log("System", "🗑️ Chat cleared. Conversation memory reset.")
        self.log("System", "🧠 Personal memory (name, facts) is still saved!")
        self.log("System", "✨ Welcome back! I'm Jarvis, built by SCOEP CSE B.Tech 2022.")

# ============================================================
#  MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    # Check dependencies
    missing = []
    for package, name in [
        ('customtkinter', 'customtkinter'),
        ('speech_recognition', 'speechrecognition'),
        ('pygame', 'pygame'),
        ('openai', 'openai'),
        ('tavily', 'tavily-python')
    ]:
        try:
            __import__(package)
        except ImportError:
            missing.append(name)

    if missing:
        print("❌ Missing required packages:")
        print(f"   {', '.join(missing)}")
        print("\n📦 Install with:")
        print("pip install customtkinter speechrecognition pygame openai tavily-python edge-tts")
        input("\nPress Enter to exit...")
        exit(1)

    # Check API keys
    if OPENROUTER_API_KEY == " ":
        print("\n⚠️  WARNING: OpenRouter API key not configured!")
        print("   Get your free key at: https://openrouter.ai/keys")
        print("   Then paste it in the code\n")
        
    if TAVILY_API_KEY == " ":
        print("⚠️  WARNING: Tavily API key not configured!")
        print("   Get your free key at: https://app.tavily.com")
        print("   1000 free searches/month!\n")

    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║         🤖  J A R V I S  A I  -  S C O E P  🧠              ║
    ║                                                              ║
    ║      🎓 Built by CSE B.Tech Batch 2022                       ║
    ║      📍 Satpuda College of Engineering & Polytechnic         ║
    ║      👨‍🏫 Guided by Dr. Amit Shukla & Mr. Ajay Garg           ║
    ║                                                              ║
    ║      🧠 MEMORY ENABLED - Remembers user facts                ║
    ║      💾 Saves to jarvis_memory.json                          ║
    ║      📋 Reminders - jarvis_reminders.json                    ║
    ║      • Remember that... / My name is...                      ║
    ║      • Remind me in 5 minutes...                             ║
    ║      • Calculate / Convert / Open website                    ║
    ║                                                              ║
    ║      • Predefined knowledge base with 4-tier matching        ║
    ║      • Real-time web search (Tavily)                         ║
    ║      • Auto-correction for noisy audio                       ║
    ║      • Wake word: "Jarvis" (Auto-enabled)                    ║
    ║      • Complete sentence listening (10s timeout/15s phrase)  ║
    ║      • Hindi & English support (हिंदी/English)               ║
    ╚══════════════════════════════════════════════════════════════╝
    """)

    app = JarvisGUI()
    app.mainloop()