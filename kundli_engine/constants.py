"""Vedic astrology constants, Ashtakoota lookup tables, and compatibility matrices."""

from __future__ import annotations

from typing import Dict, FrozenSet, Tuple

RASHIS: Tuple[str, ...] = (
    "Mesha (Aries)",
    "Vrishabha (Taurus)",
    "Mithuna (Gemini)",
    "Karka (Cancer)",
    "Simha (Leo)",
    "Kanya (Virgo)",
    "Tula (Libra)",
    "Vrishchika (Scorpio)",
    "Dhanu (Sagittarius)",
    "Makara (Capricorn)",
    "Kumbha (Aquarius)",
    "Meena (Pisces)",
)

RASHI_SHORT: Tuple[str, ...] = (
    "Mesha",
    "Vrishabha",
    "Mithuna",
    "Karka",
    "Simha",
    "Kanya",
    "Tula",
    "Vrishchika",
    "Dhanu",
    "Makara",
    "Kumbha",
    "Meena",
)

RASHI_LORDS: Tuple[str, ...] = (
    "Mars",     # 0 Mesha
    "Venus",    # 1 Vrishabha
    "Mercury",  # 2 Mithuna
    "Moon",     # 3 Karka
    "Sun",      # 4 Simha
    "Mercury",  # 5 Kanya
    "Venus",    # 6 Tula
    "Mars",     # 7 Vrishchika
    "Jupiter",  # 8 Dhanu
    "Saturn",   # 9 Makara
    "Saturn",   # 10 Kumbha
    "Jupiter",  # 11 Meena
)

NAKSHATRAS: Tuple[str, ...] = (
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
)

VIMSHOTTARI_LORDS: Tuple[str, ...] = (
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
)

NAKSHATRA_LORDS: Tuple[str, ...] = tuple(
    VIMSHOTTARI_LORDS[i % 9] for i in range(27)
)

VIMSHOTTARI_YEARS: Dict[str, float] = {
    "Ketu": 7.0,
    "Venus": 20.0,
    "Sun": 6.0,
    "Moon": 10.0,
    "Mars": 7.0,
    "Rahu": 18.0,
    "Jupiter": 16.0,
    "Saturn": 19.0,
    "Mercury": 17.0,
}

# Varna (1 point): based on Moon Rashi
# Rank: Brahmin=4 > Kshatriya=3 > Vaishya=2 > Shudra=1
RASHI_VARNA: Tuple[Tuple[str, int], ...] = (
    ("Kshatriya", 3),  # 0 Mesha
    ("Vaishya", 2),    # 1 Vrishabha
    ("Shudra", 1),     # 2 Mithuna
    ("Brahmin", 4),    # 3 Karka
    ("Kshatriya", 3),  # 4 Simha
    ("Vaishya", 2),    # 5 Kanya
    ("Shudra", 1),     # 6 Tula
    ("Brahmin", 4),    # 7 Vrishchika
    ("Kshatriya", 3),  # 8 Dhanu
    ("Vaishya", 2),    # 9 Makara
    ("Shudra", 1),     # 10 Kumbha
    ("Brahmin", 4),    # 11 Meena
)

# Vashya (2 points): categories = Chatushpada, Manava, Jalachara, Vanachara, Keeta
VASHYA_MATRIX: Dict[Tuple[str, str], float] = {
    # (bride_vashya, groom_vashya) -> score
    ("Chatushpada", "Chatushpada"): 2.0,
    ("Chatushpada", "Manava"): 1.0,
    ("Chatushpada", "Jalachara"): 1.0,
    ("Chatushpada", "Vanachara"): 0.0,
    ("Chatushpada", "Keeta"): 1.0,
    ("Manava", "Chatushpada"): 1.0,
    ("Manava", "Manava"): 2.0,
    ("Manava", "Jalachara"): 0.5,
    ("Manava", "Vanachara"): 0.0,
    ("Manava", "Keeta"): 1.0,
    ("Jalachara", "Chatushpada"): 1.0,
    ("Jalachara", "Manava"): 0.5,
    ("Jalachara", "Jalachara"): 2.0,
    ("Jalachara", "Vanachara"): 1.0,
    ("Jalachara", "Keeta"): 1.0,
    ("Vanachara", "Chatushpada"): 0.0,
    ("Vanachara", "Manava"): 0.0,
    ("Vanachara", "Jalachara"): 1.0,
    ("Vanachara", "Vanachara"): 2.0,
    ("Vanachara", "Keeta"): 0.0,
    ("Keeta", "Chatushpada"): 1.0,
    ("Keeta", "Manava"): 1.0,
    ("Keeta", "Jalachara"): 1.0,
    ("Keeta", "Vanachara"): 0.0,
    ("Keeta", "Keeta"): 2.0,
}

# Yoni (4 points): 14 animal types mapped to 27 Nakshatras
YONI_TYPES: Tuple[str, ...] = (
    "Ashwa",     # 0 Horse
    "Gaja",      # 1 Elephant
    "Mesha",     # 2 Sheep
    "Sarpa",     # 3 Serpent
    "Shwana",    # 4 Dog
    "Marjara",   # 5 Cat
    "Mushaka",   # 6 Rat
    "Gau",       # 7 Cow
    "Mahisha",   # 8 Buffalo
    "Vyaghra",   # 9 Tiger
    "Mriga",     # 10 Deer
    "Vanara",    # 11 Monkey
    "Nakula",    # 12 Mongoose
    "Simha",     # 13 Lion
)

NAKSHATRA_YONI_IDX: Tuple[int, ...] = (
    0,   # 0 Ashwini -> Ashwa
    1,   # 1 Bharani -> Gaja
    2,   # 2 Krittika -> Mesha
    3,   # 3 Rohini -> Sarpa
    3,   # 4 Mrigashira -> Sarpa
    4,   # 5 Ardra -> Shwana
    5,   # 6 Punarvasu -> Marjara
    2,   # 7 Pushya -> Mesha
    5,   # 8 Ashlesha -> Marjara
    6,   # 9 Magha -> Mushaka
    6,   # 10 Purva Phalguni -> Mushaka
    7,   # 11 Uttara Phalguni -> Gau
    8,   # 12 Hasta -> Mahisha
    9,   # 13 Chitra -> Vyaghra
    8,   # 14 Swati -> Mahisha
    9,   # 15 Vishakha -> Vyaghra
    10,  # 16 Anuradha -> Mriga
    10,  # 17 Jyeshtha -> Mriga
    4,   # 18 Mula -> Shwana
    11,  # 19 Purva Ashadha -> Vanara
    12,  # 20 Uttara Ashadha -> Nakula
    11,  # 21 Shravana -> Vanara
    13,  # 22 Dhanishta -> Simha
    0,   # 23 Shatabhisha -> Ashwa
    13,  # 24 Purva Bhadrapada -> Simha
    7,   # 25 Uttara Bhadrapada -> Gau
    1,   # 26 Revati -> Gaja
)

# 14x14 Yoni compatibility matrix (indices follow YONI_TYPES)
YONI_MATRIX: Tuple[Tuple[int, ...], ...] = (
    # As Ga Me Sa Sh Ma Mu Go Mh Vy Mr Va Na Si
    (4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1),  # 0 Ashwa
    (2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0),  # 1 Gaja
    (2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1),  # 2 Mesha
    (3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2),  # 3 Sarpa
    (2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1),  # 4 Shwana
    (2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1),  # 5 Marjara
    (2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2),  # 6 Mushaka
    (1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 2, 2, 2, 2),  # 7 Gau
    (0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1),  # 8 Mahisha
    (1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 1, 3),  # 9 Vyaghra
    (3, 2, 2, 2, 0, 3, 2, 2, 2, 1, 4, 2, 2, 1),  # 10 Mriga
    (3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 2, 2),  # 11 Vanara
    (2, 2, 3, 0, 1, 2, 1, 2, 2, 1, 2, 2, 4, 1),  # 12 Nakula
    (1, 0, 1, 2, 1, 1, 2, 2, 1, 3, 1, 2, 1, 4),  # 13 Simha
)

# Natural planetary friendships (Naisargika Maitri)
PLANET_FRIENDS: Dict[str, FrozenSet[str]] = {
    "Sun": frozenset({"Moon", "Mars", "Jupiter"}),
    "Moon": frozenset({"Sun", "Mercury"}),
    "Mars": frozenset({"Sun", "Moon", "Jupiter"}),
    "Mercury": frozenset({"Sun", "Venus"}),
    "Jupiter": frozenset({"Sun", "Moon", "Mars"}),
    "Venus": frozenset({"Mercury", "Saturn"}),
    "Saturn": frozenset({"Mercury", "Venus"}),
}

PLANET_ENEMIES: Dict[str, FrozenSet[str]] = {
    "Sun": frozenset({"Venus", "Saturn"}),
    "Moon": frozenset(),
    "Mars": frozenset({"Mercury"}),
    "Mercury": frozenset({"Moon"}),
    "Jupiter": frozenset({"Mercury", "Venus"}),
    "Venus": frozenset({"Sun", "Moon"}),
    "Saturn": frozenset({"Sun", "Moon", "Mars"}),
}

# Gana (6 points): Deva, Manushya, Rakshasa
NAKSHATRA_GANA: Tuple[str, ...] = (
    "Deva",      # 0 Ashwini
    "Manushya",  # 1 Bharani
    "Rakshasa",  # 2 Krittika
    "Manushya",  # 3 Rohini
    "Deva",      # 4 Mrigashira
    "Manushya",  # 5 Ardra
    "Deva",      # 6 Punarvasu
    "Deva",      # 7 Pushya
    "Rakshasa",  # 8 Ashlesha
    "Rakshasa",  # 9 Magha
    "Manushya",  # 10 Purva Phalguni
    "Manushya",  # 11 Uttara Phalguni
    "Deva",      # 12 Hasta
    "Rakshasa",  # 13 Chitra
    "Deva",      # 14 Swati
    "Rakshasa",  # 15 Vishakha
    "Deva",      # 16 Anuradha
    "Rakshasa",  # 17 Jyeshtha
    "Rakshasa",  # 18 Mula
    "Manushya",  # 19 Purva Ashadha
    "Manushya",  # 20 Uttara Ashadha
    "Deva",      # 21 Shravana
    "Rakshasa",  # 22 Dhanishta
    "Rakshasa",  # 23 Shatabhisha
    "Manushya",  # 24 Purva Bhadrapada
    "Manushya",  # 25 Uttara Bhadrapada
    "Deva",      # 26 Revati
)

GANA_MATRIX: Dict[Tuple[str, str], float] = {
    # (bride_gana, groom_gana) -> score
    ("Deva", "Deva"): 6.0,
    ("Deva", "Manushya"): 5.0,
    ("Deva", "Rakshasa"): 1.0,
    ("Manushya", "Deva"): 6.0,
    ("Manushya", "Manushya"): 6.0,
    ("Manushya", "Rakshasa"): 0.0,
    ("Rakshasa", "Deva"): 0.0,
    ("Rakshasa", "Manushya"): 0.0,
    ("Rakshasa", "Rakshasa"): 6.0,
}

# Nadi (8 points): Sarpakar / oscillating Adi-Madhya-Antya sequence
NAKSHATRA_NADI: Tuple[str, ...] = (
    "Adi",     # 0 Ashwini
    "Madhya",  # 1 Bharani
    "Antya",   # 2 Krittika
    "Antya",   # 3 Rohini
    "Madhya",  # 4 Mrigashira
    "Adi",     # 5 Ardra
    "Adi",     # 6 Punarvasu
    "Madhya",  # 7 Pushya
    "Antya",   # 8 Ashlesha
    "Antya",   # 9 Magha
    "Madhya",  # 10 Purva Phalguni
    "Adi",     # 11 Uttara Phalguni
    "Adi",     # 12 Hasta
    "Madhya",  # 13 Chitra
    "Antya",   # 14 Swati
    "Antya",   # 15 Vishakha
    "Madhya",  # 16 Anuradha
    "Adi",     # 17 Jyeshtha
    "Adi",     # 18 Mula
    "Madhya",  # 19 Purva Ashadha
    "Antya",   # 20 Uttara Ashadha
    "Antya",   # 21 Shravana
    "Madhya",  # 22 Dhanishta
    "Adi",     # 23 Shatabhisha
    "Adi",     # 24 Purva Bhadrapada
    "Madhya",  # 25 Uttara Bhadrapada
    "Antya",   # 26 Revati
)

# Panchang constants
TITHIS: Tuple[str, ...] = (
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dwadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dwadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya",
)

NITYA_YOGAS: Tuple[str, ...] = (
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva",
    "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
    "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla",
    "Brahma", "Indra", "Vaidhriti",
)

# Manglik Dosha houses & sign properties
MANGLIK_HOUSES: FrozenSet[int] = frozenset({1, 2, 4, 7, 8, 12})
MARS_OWN_OR_EXALTED_RASHIS: FrozenSet[int] = frozenset({0, 7, 9})  # Mesha, Vrishchika, Makara
BENEFIC_PLANETS: FrozenSet[str] = frozenset({"Jupiter", "Venus"})
