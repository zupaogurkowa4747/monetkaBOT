COURSES_DATA = {
    "szkola": {
        "nazwa": "Szkoła Średnia",
        "cena": 500,
        "czas": 30,
        "wymaga": None,
    },
    "programowanie": {
        "nazwa": "Bootcamp Programowania",
        "cena": 1500,
        "czas": 60,
        "wymaga": "szkola",
    },
    "sieci": {
        "nazwa": "Certyfikat Administratora Sieci (CCNA)",
        "cena": 7500,
        "czas": 120,
        "wymaga": "programowanie",
    },
    "cybersec": {
        "nazwa": "Studia: Ethical Hacking & Cybersec",
        "cena": 25000,
        "czas": 180,
        "wymaga": "sieci",
    },
    "analiza_danych": {
        "nazwa": "Certyfikat Data Analyst (SQL & Python)",
        "cena": 7500    ,
        "czas": 120,
        "wymaga": "programowanie",
    },
    "ai": {
        "nazwa": "Studia Inżynierskie: AI & Machine Learning",
        "cena": 27500,
        "czas": 180,
        "wymaga": "analiza_danych",
    },
    "silniki_gier": {
        "nazwa": "Szkolenie: Silniki Unity & Unreal",
        "cena": 15000,
        "czas": 120,
        "wymaga": "programowanie",
    },
    "gamedev": {
        "nazwa": "Akademia GameDev & Projektowania Gier",
        "cena": 50000,
        "czas": 300,
        "wymaga": "silniki_gier",
    },
}

# --- DANE DO WYŚWIETLANIA W MENU !PRACE (POUKŁADANE STRONAMI) ---
JOBS_DATA = {
    # --- STRONA 1: Start & Usługi ---
    "żebrak": {
        "name": "Żebrak", "emoji": "🪙", "page": 1,
        "salary": "15–130 monet", "req_lvl": 1, "req_course": "Brak",
        "desc": "Zbieranie drobnych na ulicy – czysty hazard!"
    },
    "zmywak": {
        "name": "Zmywak", "emoji": "🧽", "page": 1,
        "salary": "60–90 monet", "req_lvl": 1, "req_course": "Brak",
        "desc": "Pucowanie garów. Ciężka praca, ale wypłata pewna."
    },
    "barman": {
        "name": "Barman", "emoji": "🍹", "page": 1,
        "salary": "180–280 monet", "req_lvl": 3, "req_course": "`szkola`",
        "desc": "Mieszanie drinków i zgarnianie soczystych napiwków."
    },
    "ochroniarz": {
        "name": "Ochroniarz", "emoji": "🛡️", "page": 1,
        "salary": "180–280 monet", "req_lvl": 3, "req_course": "`szkola`",
        "desc": "Pilnowanie porządku i użeranie się z klientami."
    },

    # --- STRONA 2: Pomost IT & Ścieżka AI ---
    "programista": {
        "name": "Programista", "emoji": "💻", "page": 2,
        "salary": "350–600 monet", "req_lvl": 5, "req_course": "`programowanie`",
        "desc": "Junior Developer – oficjalna przepustka do świata IT."
    },
    "analityk_danych": {
        "name": "Analityk Danych", "emoji": "📊", "page": 2,
        "salary": "900–1500 monet", "req_lvl": 10, "req_course": "`analiza_danych`",
        "desc": "Wymaga: Programista (10 lvl) | Prześwietlanie baz SQL."
    },
    "inzynier_ai": {
        "name": "Inżynier AI", "emoji": "🤖", "page": 2,
        "salary": "3400-3600 monet", "req_lvl": 15, "req_course": "`ai`",
        "desc": "Wymaga: Analityk Danych (12 lvl) | Trenowanie modeli ML."
    },

    # --- STRONA 3: Ścieżka GameDev ---
    "indie_dev": {
        "name": "Indie Dev", "emoji": "🕹️", "page": 3,
        "salary": "800–1000 monet", "req_lvl": 10, "req_course": "`silniki_gier`",
        "desc": "Wymaga: Programista (10 lvl) | Dłubanie własnej gry."
    },
    "gamedev_lead": {
        "name": "Gamedev Lead", "emoji": "🏆", "page": 3,
        "salary": "5000-6000 monet", "req_lvl": 15, "req_course": "`gamedev`",
        "desc": "Wymaga: Indie Dev (12 lvl) | Kierowanie studiem AAA."
    },

    # --- STRONA 4: Ścieżka CyberSecurity & Sieci ---
    "serwisant_sieci": {
        "name": "Serwisant Sieci", "emoji": "🔌", "page": 4,
        "salary": "900–1500 monet", "req_lvl": 10, "req_course": "`sieci`",
        "desc": "Wymaga: Programista (10 lvl) | Konfiguracja routerów."
    },
    "ethical_hacker": {
        "name": "Ethical Hacker", "emoji": "🕵️", "page": 4,
        "salary": "3000-4000 monet", "req_lvl": 15, "req_course": "`cybersec`",
        "desc": "Wymaga: Serwisant Sieci (12 lvl) | Włamania kontrolowane."
    }
}

# --- SŁOWNIK PRAC POUKŁADANY ŚCIEŻKAMI KARIERY ---
JOBS = {
    "żebrak": {
        "min": 15, "max": 130,
        "desc": "Zbieranie drobnych na ulicy – czysty hazard, ale czasem trafi się hojny przechodzień!",
        "req": None,
    },
    "zmywak": {
        "min": 60, "max": 90,
        "desc": "Pucowanie garów na zapleczu. Robota ciężka, ale wypłata pewna jak w banku.",
        "req": None,
    },

    # 2. WYMAGANA SZKOŁA ŚREDNIA (Lvl 3)
    "barman": {
        "min": 180, "max": 280,
        "desc": "Mieszanie drinków, kręcenie shakerem i zgarnianie soczystych napiwków od gości.",
        "req": "szkola",
    },
    "ochroniarz": {
        "min": 180, "max": 280,
        "desc": "Pilnowanie porządku w klubie i użeranie się z ludźmi, których poniosła fantazja.",
        "req": "szkola",
    },

    # 3. GŁÓWNY POMOST IT (Bootcamp, Lvl 5)
    "programista": {
        "min": 350, "max": 600,
        "desc": "Litry kawy, naprawianie bugów o 3 rano i oficjalna przepustka do świata IT.",
        "req": "programowanie",
    },

    # 4A. ŚCIEŻKA AI & DATA SCIENCE
    "analityk_danych": {
        "min": 900, "max": 1500,
        "desc": "Prześwietlanie baz SQL, analizowanie wykresów i przewidywanie rynkowych trendów.",
        "req": "analiza_danych",
        "prev_job": "programista",
        "prev_level": 10,
    },
    "inzynier_ai": {
        "min": 3400, "max": 3600,
        "desc": "Trenowanie modeli ML i tworzenie sztucznej inteligencji – absolutny szpan i potężna kasa.",
        "req": "ai", "req_level": 1,
        "prev_job": "analityk_danych",
        "prev_level": 12
    },

    # 4B. ŚCIEŻKA GAMEDEV (GRY)
    "indie_dev": {
        "min": 800, "max": 1000,
        "desc": "Siedzenie w piwnicy i dłubanie własnej gry. Może z tego być kolejny hit na Steamie!",
        "req": "silniki_gier",
        "prev_job": "programista",
        "prev_level": 10,
    },
    "gamedev_lead": {
        "min": 4000, "max": 5000,
        "desc": "Kierowanie własnym studiem gier, rozdzielanie zadań i wydawanie produkcji AAA.",
        "req": "gamedev", "req_level": 10,
        "prev_job": "indie_dev",
        "prev_level": 12
    },

    # 4C. ŚCIEŻKA CYBERSECURITY & SIECI
    "serwisant_sieci": {
        "min": 900, "max": 1500,
        "desc": "Zarabianie rur Ethernet, konfiguracja routerów i ratowanie serwerowni przed awarią.",
        "req": "sieci",
        "prev_job": "programista",
        "prev_level": 10,
    },
    "ethical_hacker": {
        "min": 3000, "max": 4000,
        "desc": "Kontrolowane włamania na zlecenie firm i zgarnianie grubej kasy za znalezione luki.",
        "req": "cybersec", "req_level": 1,
        "prev_job": "serwistant_sieci",
        "prev_level": 12,
    }
}

WEATHER_EFFECTS = {
    "Słonecznie ☀️": {
        "żebrak": 1.20, "zmywak": 0.95, "barman": 1.25, "ochroniarz": 1.15,
        "programista": 0.90, "serwisant_sieci": 0.90, "ethical_hacker": 0.85,
        "analityk_danych": 0.90, "inzynier_ai": 0.90, "indie_dev": 0.80, "gamedev_lead": 0.85
    },
    "Deszczowo 🌧️": {
        "żebrak": 0.70, "zmywak": 1.10, "barman": 0.85, "ochroniarz": 0.90,
        "programista": 1.30, "serwisant_sieci": 1.05, "ethical_hacker": 1.20,
        "analityk_danych": 1.20, "inzynier_ai": 1.25, "indie_dev": 1.25, "gamedev_lead": 1.20
    },
    "Burza ⛈️": {
        "żebrak": 0.40, "zmywak": 1.05, "barman": 0.70, "ochroniarz": 1.10,
        "programista": 0.50, "serwisant_sieci": 1.45, "ethical_hacker": 1.35,
        "analityk_danych": 0.70, "inzynier_ai": 0.60, "indie_dev": 0.65, "gamedev_lead": 0.70
    },
    "Śnieg ❄️": {
        "żebrak": 1.50, "zmywak": 0.90, "barman": 0.85, "ochroniarz": 0.85,
        "programista": 1.20, "serwisant_sieci": 0.95, "ethical_hacker": 1.05,
        "analityk_danych": 1.10, "inzynier_ai": 1.20, "indie_dev": 1.30, "gamedev_lead": 1.30
    },
    "Upał 🔥": {
        "żebrak": 1.20, "zmywak": 1.00, "barman": 1.40, "ochroniarz": 1.05,
        "programista": 1.10, "serwisant_sieci": 0.70, "ethical_hacker": 0.60,
        "analityk_danych": 1.10, "inzynier_ai": 1.10, "indie_dev": 1.00, "gamedev_lead": 1.00
    }
}

STOCKS = {
    # --- STRONA 1: Surowce i Bezpieczne Przystanie (Niskie / Średnie Ryzyko) ---
    "DREWNO": {"name": "Drewno Budowlane", "price": 20, "volatility": 0.02, "desc": "Tani surowiec podstawowy na start.", "page": 1},
    "MIEDZ": {"name": "Miedź Przemysłowa", "price": 60, "volatility": 0.04, "desc": "Niezbędna w elektronice.", "page": 1},
    "SREBRO": {"name": "Srebro Lokatowe", "price": 300, "volatility": 0.06, "desc": "Stabilny kruszec ze średniej półki.", "page": 1},
    "ZLOTO": {"name": "Złoto Fizyczne", "price": 2500, "volatility": 0.02, "desc": "Główna tarcza chroniąca przed inflacją.", "page": 1},

    # --- STRONA 2: Technologia i Branża IT (Średnie / Wysokie Ryzyko) ---
    "GAMEDEV": {"name": "Indie Game Studio", "price": 400, "volatility": 0.09, "desc": "Zarobki zależą od udanych premiery gier.", "page": 2},
    "AI": {"name": "Moc Obliczeniowa AI", "price": 1200, "volatility": 0.11, "desc": "Wysoki popyt na serwery ML.", "page": 2},
    "CYBERSEC": {"name": "Akcje CyberSecurity", "price": 3500, "volatility": 0.08, "desc": "Bezpieczeństwo sieciowe – stabilny wzrost.", "page": 2},
    "CHMURA": {"name": "Infrastruktura Chmurowa", "price": 8000, "volatility": 0.07, "desc": "Giganci technologiczni i serwerownie.", "page": 2},

    # --- STRONA 3: Krypto i Spekulacja (Wysokie / Ekstremalne Ryzyko) ---
    "DOGE": {"name": "PiesCoin (Memecoin)", "price": 50, "volatility": 0.50, "desc": "Ekstremalne ryzyko! Kosmiczne skoki i spadki.", "page": 3},
    "ETH": {"name": "Ethereum", "price": 4500, "volatility": 0.20, "desc": "Kryptowaluta smart kontraktów.", "page": 3},
    "BTC": {"name": "Bitcoin", "price": 18000, "volatility": 0.25, "desc": "Cyfrowe złoto z dużą zmiennością.", "page": 3},
    "ROBOTIX": {"name": "Robotix Quantum AI", "price": 50000, "volatility": 0.40, "desc": "Najdroższa akcja na giełdzie dla najbogatszych.", "page": 3}
}

SHOP = {
    "ksiazka": {"cena": 10000, "opis": "Zaawansowana książka programistyczna, daje +30% do zdobywanego EXP"},
    "mop": {"cena": 500, "opis": "Ulepszony mop, daje 10% bonusu do pracy"},
    "czapka": {"cena": 200, "opis": "Stylowa czapka dla żebraka, dająca min. 20 monet"},
}

