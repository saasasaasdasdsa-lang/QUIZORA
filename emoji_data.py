# -*- coding: utf-8 -*-
"""
emoji_data.py — QUIZORA 1,100+ Unique Emoji Guess Puzzles
Every puzzle has a unique emoji clue, 4 distinct same-category options,
and a verified correct_index (0..3). Zero duplicates.
"""

from __future__ import annotations

import random as _random
from typing import List, Tuple

EmojiPuzzle = Tuple[str, List[str], int]

# ------------------------------------------------------------------------------
# 1. CURATED MULTI-EMOJI MOVIES, SHOWS & IDIOMS
# ------------------------------------------------------------------------------
_CURATED_MOVIES: List[Tuple[str, str]] = [
    ("🦁👑🌅", "The Lion King"), ("🕷️🧑🏙️", "Spider-Man"), ("🚢❄️💔", "Titanic"),
    ("🦇🌃🃏", "The Dark Knight"), ("🧙‍♂️⚡🦉", "Harry Potter"), ("🦖🌴🚙", "Jurassic Park"),
    ("🎈🏠👴", "Up"), ("🐠🔍🌊", "Finding Nemo"), ("❄️👸⛄", "Frozen"),
    ("🐼🥋🥟", "Kung Fu Panda"), ("🤖🌱🚀", "WALL-E"), ("🐀👨‍🍳🇫🇷", "Ratatouille"),
    ("👽🚲🌕", "E.T."), ("🦈🏖️🚤", "Jaws"), ("🌪️👠🌈", "The Wizard of Oz"),
    ("👻🚫📞", "Ghostbusters"), ("🕰️🚗⚡", "Back to the Future"), ("🥊🇺🇸💪", "Rocky"),
    ("🏴‍☠️⚓🗝️", "Pirates of the Caribbean"), ("💍🌋🧙", "Lord of the Rings"),
    ("🕶️💊💻", "The Matrix"), ("🌀😴🏗️", "Inception"), ("🌌🚀⏳", "Interstellar"),
    ("🏹🔥🐦", "The Hunger Games"),
    ("🦇🧛‍♂️🏰", "Dracula"), ("🦍🏙️✈️", "King Kong"), ("🐉🔥🛡️", "Game of Thrones"),
    ("🧪👨‍🔬🚐", "Breaking Bad"), ("☕🛋️🗽", "Friends"), ("🎭🏦💰", "Money Heist"),
    ("🦑🎮🔴", "Squid Game"), ("🎩🐇🫖", "Alice in Wonderland"), ("🌹👹🕰️", "Beauty and the Beast"),
    ("🧞‍♂️🪔🐒", "Aladdin"), ("🧜‍♀️🦀🌊", "The Little Mermaid"), ("🍎😴👑", "Snow White"),
    ("🎃💀🎄", "Nightmare Before Christmas"), ("🏎️🔥🛣️", "Cars"), ("🤠🚀🧸", "Toy Story"),
    ("🦸‍♂️🛡️🇺🇸", "Captain America"), ("🔨⚡🌩️", "Thor"), ("🤖❤️🧰", "Iron Man"),
    ("💚😡💪", "Hulk"), ("🐾👑🌍", "Black Panther"), ("🩺🔮🌀", "Doctor Strange"),
    ("🌌🦝🌳", "Guardians of the Galaxy"), ("🐜🔬👨‍🔬", "Ant-Man"), ("🤡🎈🌧️", "It"),
    ("🔪🚿😱", "Psycho"), ("🏨🪓❄️", "The Shining"), ("📦🧠🔍", "Se7en"),
    ("🕊️🏃‍♂️🍫", "Forrest Gump"), ("🔒⛏️🌧️", "Shawshank Redemption"), ("🐺📈💵", "Wolf of Wall Street"),
    ("🎩🎪🐘", "Dumbo"), ("🦌🌲🔥", "Bambi"), ("🐕🍝🌙", "Lady and the Tramp"),
    ("🐺👦🌿", "The Jungle Book"), ("🗡️🐉🏴", "How to Train Your Dragon"),
    ("🎸💀🌼", "Coco"), ("🧠😊😢", "Inside Out"), ("🏠👹🚪", "Monsters Inc"),
    ("🐧💃❄️", "Happy Feet"), ("🐌🏎️🏁", "Turbo"), ("🐝🌼🍯", "Bee Movie"),
    ("🦓🦁🦒", "Madagascar"), ("🦥🦣❄️", "Ice Age"), ("🐸👑💋", "Princess and the Frog"),
    ("🫅🧅🟢", "Shrek"), ("🐈👢⚔️", "Puss in Boots"), ("🕵️‍♂️🔍🎩", "Sherlock Holmes"),
    ("🍸🔫🇬🇧", "James Bond"), ("🏍️🎯💣", "Mission Impossible"), ("🏎️👨‍👩‍👦‍👦💨", "Fast & Furious"),
    ("🥊👑🇮🇳", "Dangal"), ("🏏🏆🇮🇳", "Lagaan"), ("🎓3️⃣😄", "3 Idiots"),
    ("🚂❤️🌼", "DDLJ"), ("👮‍♂️🐯🔥", "Singham"), ("🗡️👑🐘", "Baahubali"),
    ("🌲🪓🔥", "Pushpa"), ("🔥🌊🤝", "RRR"), ("⛏️🥇💥", "KGF"),
    ("🚗🕵️‍♂️🚓", "Drishyam"), ("🚌❤️🌧️", "Premam"), ("🐅🔥👑", "Vikram"),
    ("👻😂🏠", "Bhool Bhulaiyaa"), ("👽📡🙏", "PK"), ("🕺🎵💃", "Rockstar"),
    ("🚀🇮🇳🔬", "Mission Mangal"), ("🏏🧢🏆", "MS Dhoni"), ("🥋👦🏆", "Karate Kid"),
    ("🌊🏄‍♀️🛶", "Moana"), ("🔥💧💨", "Elemental"), ("🎻👻🎹", "Soul"),
    ("🦇👦🕸️", "Across the Spider-Verse"), ("🦖🏝️🌋", "Jurassic World"),
    ("🚗⚡🌆", "Drive"), ("👨‍🚀🥔🔴", "The Martian"), ("🏜️🐛⚔️", "Dune"),
    ("💣☢️🎩", "Oppenheimer"), ("💗👠🏠", "Barbie"), ("🏎️🏁🇬🇧", "Ford v Ferrari"),
    ("🎹🌆💃", "La La Land"), ("🥊🦍🏆", "Creed"), ("🚢🌊🐅", "Life of Pi"),
    ("💰🏚️🍑", "Parasite"), ("🐶🔫🚗", "John Wick"), ("🧟‍♂️🚄🇰🇷", "Train to Busan"),
    ("👦🌊🐳", "Free Willy"), ("🐱🎩🪄", "Cat in the Hat"), ("🐶🎾🏆", "Air Bud"),
    ("🦅🇺🇸✈️", "Top Gun"), ("🦈🌪️😂", "Sharknado"), ("🌊🛳️🌋", "2012"),
    ("👾🎮🕹️", "Wreck-It Ralph"), ("🐼🌸🎋", "Mulan"), ("🧸🐻🍯", "Winnie the Pooh"),
    ("🐴🏜️🐎", "Spirit"), ("🐒👑🪨", "Planet of the Apes"), ("🤖🚓🌆", "RoboCop"),
    ("👻🏚️👧", "Corpse Bride"), ("🧚‍♀️✨🪝", "Peter Pan"), ("🐶⚡📺", "Bolt"),
    ("🐿️🌰🏃", "Over the Hedge"), ("🐓🚀🥧", "Chicken Run"), ("🐑🚜🏡", "Shaun the Sheep"),
    ("🦊🐰🚓", "Zootopia"), ("🐨🎤🎭", "Sing"), ("🐙🐠🌊", "Finding Dory"),
    ("🌋🏝️🦕", "The Good Dinosaur"), ("🏹🐻🏴", "Brave"), ("🗼💇‍♀️✨", "Tangled"),
    ("🦇👨🍷", "Hotel Transylvania"), ("😈👗🐶", "101 Dalmatians"),
    ("⚔️🏟️🏛️", "Gladiator"), ("🚢⚓⚔️", "Dunkirk"), ("🪖💊🙏", "Hacksaw Ridge"),
    ("🎶👩‍👧‍👧⛰️", "Sound of Music"), ("☂️👜✨", "Mary Poppins"), ("🍫🏭🎫", "Charlie & Chocolate Factory"),
]

# ------------------------------------------------------------------------------
# 2. CURATED IDIOMS, PHRASES & FUN COMBOS
# ------------------------------------------------------------------------------
_CURATED_PHRASES: List[Tuple[str, str]] = [
    ("⏰💸", "Time is Money"), ("🍎👨‍⚕️", "An Apple a Day"), ("🌧️🐱🐶", "Raining Cats and Dogs"),
    ("💔🩹", "Heartbreak"), ("🔥❄️", "Hot and Cold"), ("🧠💡", "Bright Idea"),
    ("🐝🍯", "Busy as a Bee"), ("🐢🏁", "Slow and Steady"), ("🐟💧", "Fish out of Water"),
    ("🌙⭐", "Good Night"), ("☀️🕶️", "Sunny Day"), ("☕📰", "Morning Routine"),
    ("🎂🕯️", "Birthday Wish"), ("📚🎓", "Graduation"), ("💍👰", "Wedding"),
    ("✈️🧳", "Vacation"), ("🏕️🔥", "Camping Trip"), ("🍿🎬", "Movie Night"),
    ("🎮🎧", "Gaming Time"), ("🏋️‍♂️💪", "Workout"), ("🧘‍♀️🌿", "Meditation"),
    ("🛌💤", "Deep Sleep"), ("🚨🚒", "Fire Emergency"), ("🚓🚨", "Police Chase"),
    ("🚑🏥", "Hospital Rush"), ("💌❤️", "Love Letter"), ("🎁🎄", "Christmas Gift"),
    ("🎃👻", "Halloween Night"), ("🎆🗓️", "New Year"), ("🪔✨", "Diwali Lights"),
    ("🌙🤲", "Eid Mubarak"), ("🎨🌈", "Holi Colors"), ("🌸🌼", "Spring Season"),
    ("🍁🍂", "Autumn Season"), ("⛄🧣", "Winter Season"), ("🏖️🍦", "Summer Season"),
    ("📸🌅", "Sunset Photo"), ("🚗⛽", "Road Trip"), ("🛒🛍️", "Shopping Spree"),
    ("🍳☕", "Breakfast"), ("🥗💧", "Healthy Diet"), ("🍕🥤", "Fast Food"),
    ("🎤🌟", "Pop Star"), ("🏆🥇", "World Champion"), ("🤝🌍", "World Peace"),
    ("🌱🌳", "Go Green"), ("♻️🌍", "Recycle"), ("💡🔌", "Save Electricity"),
    ("🔒🔑", "Top Secret"), ("📞💬", "Phone Call"), ("📧📎", "Email Attachment"),
    ("🌐🔎", "Web Search"), ("💳📱", "Digital Payment"), ("📦🚚", "Home Delivery"),
    ("🗺️🧭", "Treasure Hunt"), ("🎯✅", "Bullseye"), ("🛑🚦", "Traffic Stop"),
    ("⚡🔋", "Fast Charge"), ("🎵💃", "Dance Party"), ("📖😴", "Bedtime Story"),
    ("🏃‍♂️💦", "Morning Jog"), ("🧹🪣", "House Cleaning"), ("🧼🤲", "Wash Hands"),
    ("🦷🪥", "Brush Teeth"), ("💇‍♂️💈", "Haircut"), ("🐶🦴", "Dog Walk"),
    ("🐱🥛", "Kitty Snack"), ("🌧️☂️", "Rainy Walk"), ("🌪️🏚️", "Storm Warning"),
    ("🔥🧯", "Fire Safety"), ("🌊🏄", "Surfing Wave"), ("⛷️🏔️", "Ski Trip"),
    ("🤿🐠", "Scuba Diving"), ("🚴‍♂️⛰️", "Mountain Biking"), ("🎣🚤", "Fishing Trip"),
    ("🎤🎶", "Karaoke Night"), ("🎭🎟️", "Theater Show"), ("🏟️📣", "Live Match"),
    ("🧑‍🍳🔥", "Master Chef"), ("🌿🍵", "Green Tea"), ("🧊🍋", "Lemonade"),
    ("🍓🥛", "Strawberry Shake"), ("🍫🎂", "Chocolate Cake"), ("🧀🍕", "Cheese Pizza"),
]

# ------------------------------------------------------------------------------
# 3. SEMANTIC SINGLE / COMBO CATEGORY POOLS (Every option from same category!)
# ------------------------------------------------------------------------------
_ANIMALS: List[Tuple[str, str]] = [
    ("🐶", "Dog"), ("🐱", "Cat"), ("🐭", "Mouse"), ("🐹", "Hamster"), ("🐰", "Rabbit"),
    ("🦊", "Fox"), ("🐻", "Bear"), ("🐼", "Panda"), ("🐨", "Koala"), ("🐯", "Tiger"),
    ("🦁", "Lion"), ("🐮", "Cow"), ("🐷", "Pig"), ("🐸", "Frog"), ("🐵", "Monkey"),
    ("🐔", "Chicken"), ("🐧", "Penguin"), ("🐦", "Bird"), ("🐤", "Chick"), ("🦆", "Duck"),
    ("🦅", "Eagle"), ("🦉", "Owl"), ("🦇", "Bat"), ("🐺", "Wolf"), ("🐗", "Boar"),
    ("🐴", "Horse"), ("🦄", "Unicorn"), ("🐝", "Honeybee"), ("🐛", "Caterpillar"), ("🦋", "Butterfly"),
    ("🐌", "Snail"), ("🐞", "Ladybug"), ("🐜", "Ant"), ("🦟", "Mosquito"), ("🦗", "Cricket Insect"),
    ("🕷️", "Spider"), ("🦂", "Scorpion"), ("🐢", "Turtle"), ("🐍", "Snake"), ("🦎", "Lizard"),
    ("🦖", "T-Rex"), ("🦕", "Sauropod"), ("🐙", "Octopus"), ("🦑", "Squid"), ("🦐", "Shrimp"),
    ("🦞", "Lobster"), ("🦀", "Crab"), ("🐡", "Blowfish"), ("🐠", "Tropical Fish"), ("🐟", "Fish"),
    ("🐬", "Dolphin"), ("🐳", "Whale"), ("🦈", "Shark"), ("🐊", "Crocodile"), ("🦓", "Zebra"),
    ("🦍", "Gorilla"), ("🦧", "Orangutan"), ("🐘", "Elephant"), ("🦛", "Hippo"), ("🦏", "Rhino"),
    ("🐪", "Camel"), ("🦒", "Giraffe"), ("🦘", "Kangaroo"), ("🦬", "Bison"), ("🐃", "Water Buffalo"),
    ("🐂", "Ox"), ("🐏", "Ram"), ("🐑", "Sheep"), ("🦙", "Llama"), ("🐐", "Goat"),
    ("🦌", "Deer"), ("🐕", "Poodle"), ("🐓", "Rooster"), ("🦃", "Turkey"), ("🦤", "Dodo"),
    ("🦚", "Peacock"), ("🦜", "Parrot"), ("🦢", "Swan"), ("🦩", "Flamingo"), ("🕊️", "Dove"),
    ("🦝", "Raccoon"), ("🦨", "Skunk"), ("🦡", "Badger"), ("🦫", "Beaver"), ("🦦", "Otter"),
    ("🦥", "Sloth"), ("🐿️", "Chipmunk"), ("🦔", "Hedgehog"), ("🐉", "Dragon"), ("🦭", "Seal"),
    ("🪼", "Jellyfish"), ("🫏", "Donkey"), ("🫎", "Moose"), ("🪿", "Goose"), ("🐦‍⬛", "Crow"),
    ("🪲", "Beetle"), ("🪳", "Cockroach"), ("🪰", "Fly"), ("🪱", "Worm"), ("🐆", "Leopard"),
    ("🐅", "Bengal Tiger"), ("🐈‍⬛", "Black Cat"), ("🐻‍❄️", "Polar Bear"), ("🐕‍🦺", "Service Dog"), ("🐩", "Show Poodle"),
]

_FOOD_DRINK: List[Tuple[str, str]] = [
    ("🍏", "Green Apple"), ("🍎", "Red Apple"), ("🍐", "Pear"), ("🍊", "Orange"), ("🍋", "Lemon"),
    ("🍌", "Banana"), ("🍉", "Watermelon"), ("🍇", "Grapes"), ("🍓", "Strawberry"), ("🫐", "Blueberries"),
    ("🍈", "Melon"), ("🍒", "Cherries"), ("🍑", "Peach"), ("🥭", "Mango"), ("🍍", "Pineapple"),
    ("🥥", "Coconut"), ("🥝", "Kiwi"), ("🍅", "Tomato"), ("🫒", "Olive"), ("🥑", "Avocado"),
    ("🍆", "Eggplant"), ("🥔", "Potato"), ("🥕", "Carrot"), ("🌽", "Corn"), ("🌶️", "Chili Pepper"),
    ("🫑", "Bell Pepper"), ("🥒", "Cucumber"), ("🥬", "Leafy Greens"), ("🥦", "Broccoli"), ("🧄", "Garlic"),
    ("🧅", "Onion"), ("🍄", "Mushroom"), ("🥜", "Peanuts"), ("🌰", "Chestnut"), ("🍞", "Bread"),
    ("🥐", "Croissant"), ("🥖", "Baguette"), ("🫓", "Flatbread"), ("🥨", "Pretzel"), ("🥯", "Bagel"),
    ("🥞", "Pancakes"), ("🧇", "Waffle"), ("🧀", "Cheese"), ("🍖", "Meat on Bone"), ("🍗", "Poultry Leg"),
    ("🥩", "Steak"), ("🥓", "Bacon"), ("🍔", "Burger"), ("🍟", "French Fries"), ("🍕", "Pizza"),
    ("🌭", "Hot Dog"), ("🥪", "Sandwich"), ("🌮", "Taco"), ("🌯", "Burrito"), ("🫔", "Tamale"),
    ("🥙", "Stuffed Flatbread"), ("🧆", "Falafel"), ("🥚", "Egg"), ("🍳", "Fried Egg"), ("🥘", "Paella"),
    ("🍲", "Hot Pot"), ("🫕", "Fondue"), ("🥣", "Soup Bowl"), ("🥗", "Salad"), ("🍿", "Popcorn"),
    ("🧈", "Butter"), ("🧂", "Salt"), ("🥫", "Canned Food"), ("🍱", "Bento Box"), ("🍘", "Rice Cracker"),
    ("🍙", "Rice Ball"), ("🍚", "Cooked Rice"), ("🍛", "Curry Rice"), ("🍜", "Ramen Noodles"), ("🍝", "Spaghetti"),
    ("🍠", "Sweet Potato"), ("🍢", "Oden"), ("🍣", "Sushi"), ("🍤", "Fried Shrimp"), ("🍥", "Fish Cake"),
    ("🥮", "Moon Cake"), ("🍡", "Dango"), ("🥟", "Dumpling"), ("🥠", "Fortune Cookie"), ("🥡", "Takeout Box"),
    ("🍦", "Soft Ice Cream"), ("🍧", "Shaved Ice"), ("🍨", "Ice Cream Bowl"), ("🍩", "Doughnut"), ("🍪", "Cookie"),
    ("🎂", "Birthday Cake"), ("🍰", "Shortcake"), ("🧁", "Cupcake"), ("🥧", "Pie"), ("🍫", "Chocolate Bar"),
    ("🍬", "Candy"), ("🍭", "Lollipop"), ("🍮", "Custard"), ("🍯", "Honey"), ("🍼", "Baby Bottle"),
    ("🥛", "Glass of Milk"), ("☕", "Coffee"), ("🫖", "Teapot"), ("🍵", "Green Tea"), ("🧃", "Juice Box"),
    ("🥤", "Soda Cup"), ("🧋", "Bubble Tea"), ("🧉", "Mate Drink"), ("🧊", "Ice Cube"), ("🫚", "Ginger"),
    ("🫛", "Pea Pod"), ("🫘", "Beans"), ("🫙", "Glass Jar"), ("🥣🥄", "Breakfast Cereal"), ("🍚🍛", "Biryani Plate"),
]

_COUNTRIES: List[Tuple[str, str]] = [
    ("🇮🇳", "India"), ("🇺🇸", "United States"), ("🇬🇧", "United Kingdom"), ("🇯🇵", "Japan"),
    ("🇰🇷", "South Korea"), ("🇨🇳", "China"), ("🇫🇷", "France"), ("🇩🇪", "Germany"),
    ("🇮🇹", "Italy"), ("🇪🇸", "Spain"), ("🇵🇹", "Portugal"), ("🇷🇺", "Russia"),
    ("🇧🇷", "Brazil"), ("🇦🇷", "Argentina"), ("🇲🇽", "Mexico"), ("🇨🇦", "Canada"),
    ("🇦🇺", "Australia"), ("🇳🇿", "New Zealand"), ("🇿🇦", "South Africa"), ("🇪🇬", "Egypt"),
    ("🇳🇬", "Nigeria"), ("🇰🇪", "Kenya"), ("🇲🇦", "Morocco"), ("🇬🇭", "Ghana"),
    ("🇸🇦", "Saudi Arabia"), ("🇦🇪", "UAE"), ("🇶🇦", "Qatar"), ("🇰🇼", "Kuwait"),
    ("🇴🇲", "Oman"), ("🇧🇭", "Bahrain"), ("🇯🇴", "Jordan"), ("🇮🇱", "Israel"),
    ("🇹🇷", "Turkey"), ("🇮🇷", "Iran"), ("🇮🇶", "Iraq"), ("🇵🇰", "Pakistan"),
    ("🇧🇩", "Bangladesh"), ("🇱🇰", "Sri Lanka"), ("🇳🇵", "Nepal"), ("🇧🇹", "Bhutan"),
    ("🇲🇻", "Maldives"), ("🇹🇭", "Thailand"), ("🇻🇳", "Vietnam"), ("🇲🇾", "Malaysia"),
    ("🇸🇬", "Singapore"), ("🇮🇩", "Indonesia"), ("🇵🇭", "Philippines"), ("🇲🇲", "Myanmar"),
    ("🇰🇭", "Cambodia"), ("🇱🇦", "Laos"), ("🇲🇳", "Mongolia"), ("🇰🇿", "Kazakhstan"),
    ("🇺🇿", "Uzbekistan"), ("🇦🇫", "Afghanistan"), ("🇳🇱", "Netherlands"), ("🇧🇪", "Belgium"),
    ("🇨🇭", "Switzerland"), ("🇦🇹", "Austria"), ("🇸🇪", "Sweden"), ("🇳🇴", "Norway"),
    ("🇩🇰", "Denmark"), ("🇫🇮", "Finland"), ("🇮🇸", "Iceland"), ("🇮🇪", "Ireland"),
    ("🇵🇱", "Poland"), ("🇨🇿", "Czechia"), ("🇭🇺", "Hungary"), ("🇷🇴", "Romania"),
    ("🇧🇬", "Bulgaria"), ("🇬🇷", "Greece"), ("🇺🇦", "Ukraine"), ("🇭🇷", "Croatia"),
    ("🇷🇸", "Serbia"), ("🇸🇰", "Slovakia"), ("🇸🇮", "Slovenia"), ("🇪🇪", "Estonia"),
    ("🇱🇻", "Latvia"), ("🇱🇹", "Lithuania"), ("🇱🇺", "Luxembourg"), ("🇲🇹", "Malta"),
    ("🇨🇾", "Cyprus"), ("🇬🇪", "Georgia"), ("🇦🇲", "Armenia"), ("🇦🇿", "Azerbaijan"),
    ("🇨🇱", "Chile"), ("🇨🇴", "Colombia"), ("🇵🇪", "Peru"), ("🇻🇪", "Venezuela"),
    ("🇪🇨", "Ecuador"), ("🇧🇴", "Bolivia"), ("🇵🇾", "Paraguay"), ("🇺🇾", "Uruguay"),
    ("🇨🇺", "Cuba"), ("🇯🇲", "Jamaica"), ("🇵🇦", "Panama"), ("🇨🇷", "Costa Rica"),
    ("🇪🇹", "Ethiopia"), ("🇹🇿", "Tanzania"), ("🇺🇬", "Uganda"), ("🇩🇿", "Algeria"),
    ("🇹🇳", "Tunisia"), ("🇱🇧", "Lebanon"), ("🇫🇯", "Fiji"), ("🇵🇭", "Philippines"),
]

_COUNTRIES_COMBO: List[Tuple[str, str]] = [
    ("🗼🥐🍷", "Paris, France"), ("🗽🚕🍕", "New York, USA"), ("🍣🗼🌸", "Tokyo, Japan"),
    ("🕌💎🇮🇳", "Agra, India"), ("🎡🚌☕", "London, UK"), ("🍕🍝🏛️", "Rome, Italy"),
    ("🐪🏜️🔺", "Cairo, Egypt"), ("🦘🪃🌉", "Sydney, Australia"), ("🏖️💃⚽", "Rio, Brazil"),
    ("🏙️🐪🌴", "Dubai, UAE"), ("🐼🥡🧱", "Beijing, China"), ("⛰️🍫⌚", "Switzerland"),
    ("🧀🌷🚲", "Netherlands"), ("🌮🌵🎸", "Mexico"), ("🍁🏒🥞", "Canada"),
    ("🦁🌄🌊", "South Africa"), ("🏛️🫒🧿", "Athens, Greece"), ("🏰🥨🍺", "Munich, Germany"),
    ("🌶️💃🐂", "Spain"), ("🎶🌴🍛", "Kerala, India"), ("🎬🌴🌊", "Mumbai, India"),
    ("🏰🌸🍵", "Kyoto, Japan"), ("🌋❄️♨️", "Iceland"), ("🕌☕🎈", "Istanbul, Turkey"),
    ("🐘🍜🏖️", "Thailand"), ("🦁🏙️🌸", "Singapore"), ("☕🥐🎭", "Vienna, Austria"),
    ("🗽🌉💻", "San Francisco"), ("🎬🌟🌴", "Los Angeles"), ("🍀🏰🎻", "Ireland"),
    ("🏔️🙏🛕", "Nepal"), ("🏝️🐠☀️", "Maldives"), ("🍵🦁🏏", "Sri Lanka"),
    ("🏔️💃🦙", "Peru"), ("💃🥩⚽", "Argentina"), ("🌺🏄‍♂️🌋", "Hawaii"),
]

_SPORTS: List[Tuple[str, str]] = [
    ("⚽", "Football"), ("🏀", "Basketball"), ("🏈", "American Football"), ("⚾", "Baseball"),
    ("🥎", "Softball"), ("🎾", "Tennis"), ("🏐", "Volleyball"), ("🏉", "Rugby"),
    ("🥏", "Frisbee"), ("🎱", "Pool Billiards"), ("🪀", "Yo-Yo"), ("🏓", "Table Tennis"),
    ("🏸", "Badminton"), ("🏒", "Ice Hockey"), ("🏑", "Field Hockey"), ("🥍", "Lacrosse"),
    ("🏏", "Cricket"), ("🪃", "Boomerang"), ("🥅", "Goal Net"), ("⛳", "Golf"),
    ("🪁", "Kite"), ("🏹", "Archery"), ("🎣", "Fishing"), ("🤿", "Diving"),
    ("🥊", "Boxing"), ("🥋", "Martial Arts"), ("🎽", "Running"), ("🛹", "Skateboarding"),
    ("🛼", "Roller Skating"), ("🛷", "Sledding"), ("⛸️", "Ice Skating"), ("🥌", "Curling"),
    ("🎿", "Skiing"), ("⛷️", "Alpine Skiing"), ("🏂", "Snowboarding"), ("🪂", "Paragliding"),
    ("🏋️", "Weightlifting"), ("🤼", "Wrestling"), ("🤸", "Gymnastics"), ("⛹️", "Dribbling"),
    ("🤺", "Fencing"), ("🤾", "Handball"), ("🏇", "Horse Racing"), ("🧘", "Yoga"),
    ("🏄", "Surfing"), ("🏊", "Swimming"), ("🤽", "Water Polo"), ("🚣", "Rowing"),
    ("🧗", "Rock Climbing"), ("🚵", "Mountain Biking"), ("🚴", "Cycling"), ("♟️", "Chess"),
    ("🎯", "Darts"), ("🎳", "Bowling"), ("🏆", "Trophy"), ("🥇", "Gold Medal"),
    ("🥈", "Silver Medal"), ("🥉", "Bronze Medal"), ("🏅", "Sports Medal"), ("🎮", "Esports"),
]

_PROFESSIONS: List[Tuple[str, str]] = [
    ("👨‍⚕️", "Doctor"), ("👩‍⚕️", "Nurse"), ("🧑‍🎓", "Student"), ("🧑‍🏫", "Teacher"),
    ("🧑‍⚖️", "Judge"), ("🧑‍🌾", "Farmer"), ("🧑‍🍳", "Chef"), ("🧑‍🔧", "Mechanic"),
    ("🧑‍🏭", "Factory Worker"), ("🧑‍💼", "Office Manager"), ("🧑‍🔬", "Scientist"),
    ("🧑‍💻", "Software Developer"), ("🧑‍🎤", "Singer"), ("🧑‍🎨", "Artist"),
    ("🧑‍✈️", "Pilot"), ("🧑‍🚀", "Astronaut"), ("🧑‍🚒", "Firefighter"), ("👮", "Police Officer"),
    ("🕵️", "Detective"), ("💂", "Guard"), ("🥷", "Ninja"), ("👷", "Construction Worker"),
    ("🤴", "Prince"), ("👸", "Princess"), ("🧙", "Wizard"), ("🦸", "Superhero"),
    ("🦹", "Supervillain"), ("🧚", "Fairy"), ("🧜", "Mermaid"), ("🧛", "Vampire"),
    ("🧞", "Genie"), ("🤡", "Clown"), ("🤠", "Cowboy"), ("💂‍♂️", "Royal Guard"),
    ("🩺", "Physician"), ("⚖️", "Lawyer"), ("📸", "Photographer"), ("🎥", "Filmmaker"),
    ("🎸", "Musician"), ("✍️", "Writer"), ("📰", "Journalist"), ("🦷", "Dentist"),
    ("💈", "Barber"), ("🧵", "Tailor"), ("🍞👨‍🍳", "Baker"), ("🚜👨‍🌾", "Tractor Driver"),
    ("🚚📦", "Delivery Driver"), ("🏦💰", "Banker"), ("📊💼", "Accountant"),
    ("🔧🚗", "Auto Engineer"), ("🏗️📐", "Architect"), ("🎨🖌️", "Painter"),
    ("🎤📻", "Radio Host"), ("⚓🚢", "Sailor"), ("✈️🧳", "Flight Attendant"),
]

_VEHICLES: List[Tuple[str, str]] = [
    ("🚗", "Car"), ("🚕", "Taxi"), ("🚙", "SUV"), ("🚌", "Bus"), ("🚎", "Trolleybus"),
    ("🏎️", "Race Car"), ("🚓", "Police Car"), ("🚑", "Ambulance"), ("🚒", "Fire Truck"),
    ("🚐", "Minibus"), ("🛻", "Pickup Truck"), ("🚚", "Delivery Truck"), ("🚛", "Lorry"),
    ("🚜", "Tractor"), ("🛵", "Scooter"), ("🏍️", "Motorcycle"), ("🛺", "Auto Rickshaw"),
    ("🚲", "Bicycle"), ("🛴", "Kick Scooter"), ("🛹", "Skateboard"), ("🚄", "High-Speed Train"),
    ("🚅", "Bullet Train"), ("🚆", "Train"), ("🚇", "Metro"), ("🚈", "Light Rail"),
    ("🚉", "Railway Station"), ("🚊", "Tram"), ("🚝", "Monorail"), ("🚞", "Mountain Train"),
    ("🚋", "Streetcar"), ("🚃", "Rail Car"), ("🚂", "Steam Engine"), ("✈️", "Airplane"),
    ("🛩️", "Small Plane"), ("🚀", "Rocket"), ("🛸", "UFO"), ("🚁", "Helicopter"),
    ("🛶", "Canoe"), ("⛵", "Sailboat"), ("🚤", "Speedboat"), ("🛥️", "Motorboat"),
    ("🛳️", "Cruise Ship"), ("⛴️", "Ferry"), ("🚢", "Ship"), ("⚓", "Ship Anchor"),
    ("🚡", "Cable Car"), ("🚠", "Mountain Cableway"), ("🚟", "Suspension Rail"), ("🪂", "Parachute"),
    ("🛰️", "Satellite"),
]

_NATURE_WEATHER: List[Tuple[str, str]] = [
    ("☀️", "Sun"), ("🌕", "Full Moon"), ("🌑", "New Moon"), ("🌙", "Crescent Moon"),
    ("⭐", "Star"), ("🌟", "Glowing Star"), ("🌠", "Shooting Star"), ("☄️", "Comet"),
    ("☁️", "Cloud"), ("⛅", "Partly Cloudy"), ("⛈️", "Thunderstorm"), ("🌤️", "Sun Behind Cloud"),
    ("🌧️", "Rain"), ("🌨️", "Snow"), ("🌩️", "Lightning Cloud"), ("🌪️", "Tornado"),
    ("🌫️", "Fog"), ("🌬️", "Wind"), ("🌀", "Cyclone"), ("🌈", "Rainbow"),
    ("☂️", "Umbrella"), ("⚡", "Lightning Bolt"), ("❄️", "Snowflake"), ("☃️", "Snowman"),
    ("🔥", "Fire"), ("💧", "Water Drop"), ("🌊", "Ocean Wave"), ("🌍", "Earth Globe"),
    ("🌋", "Volcano"), ("⛰️", "Mountain"), ("🏔️", "Snow Mountain"), ("🗻", "Mount Fuji"),
    ("🏜️", "Desert"), ("🏝️", "Island"), ("🏖️", "Beach"), ("🌲", "Evergreen Tree"),
    ("🌳", "Deciduous Tree"), ("🌴", "Palm Tree"), ("🌵", "Cactus"), ("🌾", "Rice Sheaf"),
    ("🌿", "Herb"), ("☘️", "Shamrock"), ("🍀", "Four-Leaf Clover"), ("🍁", "Maple Leaf"),
    ("🍂", "Fallen Leaf"), ("🍃", "Fluttering Leaf"), ("🌹", "Rose"), ("🌷", "Tulip"),
    ("🌸", "Cherry Blossom"), ("🌺", "Hibiscus"), ("🌻", "Sunflower"), ("🌼", "Blossom"),
    ("💐", "Bouquet"), ("🪴", "Potted Plant"), ("🪨", "Rock"), ("🪵", "Wood Log"),
    ("🪷", "Lotus"), ("🪸", "Coral"), ("🌅", "Sunrise"), ("🌇", "Sunset"),
]

_TECH_OBJECTS: List[Tuple[str, str]] = [
    ("⌚", "Wristwatch"), ("📱", "Smartphone"), ("💻", "Laptop"), ("🖥️", "Desktop Computer"),
    ("⌨️", "Keyboard"), ("🖱️", "Computer Mouse"), ("🖨️", "Printer"), ("🖲️", "Trackball"),
    ("🕹️", "Joystick"), ("💾", "Floppy Disk"), ("💿", "CD Disc"), ("📀", "DVD Disc"),
    ("📷", "Camera"), ("📸", "Flash Camera"), ("📹", "Camcorder"), ("🎥", "Movie Camera"),
    ("📽️", "Projector"), ("📺", "Television"), ("📻", "Radio"), ("🎙️", "Studio Mic"),
    ("🎚️", "Level Slider"), ("🎛️", "Control Knobs"), ("🧭", "Compass"), ("⏱️", "Stopwatch"),
    ("⏲️", "Timer"), ("⏰", "Alarm Clock"), ("🕰️", "Mantel Clock"), ("⏳", "Hourglass"),
    ("📡", "Satellite Dish"), ("🔋", "Battery"), ("🔌", "Electric Plug"), ("💡", "Light Bulb"),
    ("🔦", "Flashlight"), ("🕯️", "Candle"), ("🪔", "Oil Lamp"), ("🧯", "Fire Extinguisher"),
    ("🛢️", "Oil Drum"), ("💸", "Flying Money"), ("💵", "Dollar Bill"), ("💳", "Credit Card"),
    ("🪙", "Coin"), ("⚖️", "Balance Scale"), ("🧰", "Toolbox"), ("🪛", "Screwdriver"),
    ("🔧", "Wrench"), ("🔨", "Hammer"), ("⚒️", "Hammer & Pick"), ("🛠️", "Tools"),
    ("⛏️", "Pickaxe"), ("🪚", "Saw"), ("🔩", "Nut and Bolt"), ("⚙️", "Gear"),
    ("🧲", "Magnet"), ("🪜", "Ladder"), ("🧱", "Brick"), ("🔗", "Chain Link"),
    ("📎", "Paperclip"), ("✂️", "Scissors"), ("📌", "Pushpin"), ("📍", "Location Pin"),
    ("🔑", "Key"), ("🗝️", "Old Key"), ("🔒", "Locked Padlock"), ("🔓", "Unlocked Padlock"),
    ("🛡️", "Shield"), ("🗡️", "Dagger"), ("⚔️", "Crossed Swords"), ("🏹", "Bow and Arrow"),
    ("🔭", "Telescope"), ("🔬", "Microscope"), ("🧪", "Test Tube"), ("🧫", "Petri Dish"),
    ("🧬", "DNA Helix"), ("🩺", "Stethoscope"), ("💊", "Medicine Pill"), ("💉", "Syringe"),
    ("🩹", "Bandage"), ("🌡️", "Thermometer"), ("🧹", "Broom"), ("🧺", "Laundry Basket"),
    ("🧻", "Toilet Paper"), ("🪣", "Bucket"), ("🧼", "Soap"), ("🪥", "Toothbrush"),
    ("🧽", "Sponge"), ("🪞", "Mirror"), ("🪟", "Window"), ("🛏️", "Bed"),
    ("🛋️", "Sofa"), ("🪑", "Chair"), ("🚪", "Door"), ("📚", "Books"),
    ("📖", "Open Book"), ("📓", "Notebook"), ("✏️", "Pencil"), ("🖊️", "Pen"),
    ("🖌️", "Paintbrush"), ("🖍️", "Crayon"), ("📏", "Ruler"), ("📐", "Set Square"),
    ("📅", "Calendar"), ("🗑️", "Trash Bin"), ("📦", "Cardboard Box"), ("✉️", "Envelope"),
    ("🎁", "Gift Box"), ("🔔", "Bell"), ("📢", "Megaphone"), ("🔊", "Speaker"),
]

_PLACES_MUSIC: List[Tuple[str, str]] = [
    ("🏠", "House"), ("🏡", "Garden Home"), ("🏢", "Office Building"), ("🏣", "Post Office"),
    ("🏥", "Hospital"), ("🏦", "Bank"), ("🏨", "Hotel"), ("🏪", "Convenience Store"),
    ("🏫", "School"), ("🏬", "Department Store"), ("🏭", "Factory"), ("🏯", "Japanese Castle"),
    ("🏰", "European Castle"), ("💒", "Wedding Chapel"), ("🗼", "Tokyo Tower"), ("🗽", "Statue of Liberty"),
    ("⛪", "Church"), ("🕌", "Mosque"), ("🛕", "Hindu Temple"), ("🕍", "Synagogue"),
    ("⛩️", "Shinto Shrine"), ("🕋", "Kaaba"), ("⛲", "Fountain"), ("⛺", "Tent"),
    ("🌉", "Bridge at Night"), ("🎡", "Ferris Wheel"), ("🎢", "Roller Coaster"), ("🎠", "Carousel"),
    ("🏟️", "Stadium"), ("🏛️", "Museum"), ("🏗️", "Construction Site"), ("🏠🔥", "Fireplace"),
    ("🎸", "Guitar"), ("🎹", "Piano"), ("🎺", "Trumpet"), ("🎻", "Violin"),
    ("🥁", "Drum"), ("🪘", "Hand Drum"), ("🎷", "Saxophone"), ("🪗", "Accordion"),
    ("🪕", "Banjo"), ("🪈", "Flute"), ("🎧", "Headphones"), ("🎤", "Microphone"),
    ("🎼", "Musical Score"), ("🎵", "Music Note"), ("🎶", "Musical Notes"), ("🎭", "Drama Masks"),
    ("🎨", "Color Palette"), ("🎬", "Clapper Board"), ("🎟️", "Admission Ticket"), ("🎪", "Circus Tent"),
    ("🪄", "Magic Wand"), ("🎲", "Dice"), ("🧩", "Jigsaw Puzzle"), ("🪁✨", "Kite Festival"),
    ("🪅", "Pinata"), ("🪩", "Disco Ball"), ("🎆", "Fireworks"), ("🎇", "Sparkler"),
]

_CLOTHES_BODY: List[Tuple[str, str]] = [
    ("👓", "Eyeglasses"), ("🕶️", "Sunglasses"), ("🥽", "Goggles"), ("🥼", "Lab Coat"),
    ("🦺", "Safety Vest"), ("👔", "Necktie"), ("👕", "T-Shirt"), ("👖", "Jeans"),
    ("🧣", "Scarf"), ("🧤", "Gloves"), ("🧥", "Coat"), ("🧦", "Socks"),
    ("👗", "Dress"), ("👘", "Kimono"), ("🥻", "Sari"), ("🩱", "Swimsuit"),
    ("🩳", "Shorts"), ("👛", "Purse"), ("👜", "Handbag"), ("👝", "Clutch Bag"),
    ("🎒", "Backpack"), ("👞", "Dress Shoe"), ("👟", "Sneaker"), ("🥾", "Hiking Boot"),
    ("🥿", "Flat Shoe"), ("👠", "High Heel"), ("👡", "Sandal"), ("🩰", "Ballet Shoe"),
    ("👢", "Boot"), ("👑", "Crown"), ("👒", "Sun Hat"), ("🎩", "Top Hat"),
    ("🎓", "Graduation Cap"), ("🧢", "Baseball Cap"), ("🪖", "Military Helmet"), ("⛑️", "Rescue Helmet"),
    ("💍", "Ring"), ("💄", "Lipstick"), ("💎", "Diamond"), ("📿", "Prayer Beads"),
    ("❤️", "Red Heart"), ("🧠", "Brain"), ("🫀", "Anatomical Heart"), ("🫁", "Lungs"),
    ("🦷", "Tooth"), ("🦴", "Bone"), ("👀", "Eyes"), ("👂", "Ear"),
    ("👃", "Nose"), ("👄", "Lips"), ("🖐️", "Open Hand"), ("👍", "Thumbs Up"),
    ("👏", "Clapping Hands"), ("🙏", "Folded Hands"), ("💪", "Flexed Bicep"), ("✍️", "Writing Hand"),
    ("👣", "Footprints"), ("💅", "Nail Polish"), ("🪭", "Folding Fan"), ("🪮", "Hair Comb"),
]

_MOODS_FACES: List[Tuple[str, str]] = [
    ("😀", "Grinning Face"), ("😂", "Tears of Joy"), ("🥰", "Smiling with Hearts"), ("😍", "Heart Eyes"),
    ("🤩", "Star-Struck"), ("😘", "Blowing a Kiss"), ("🤪", "Zany Face"), ("🤑", "Money Mouth"),
    ("🤗", "Hugging Face"), ("🤭", "Hand Over Mouth"), ("🤫", "Shushing Face"), ("🤔", "Thinking Face"),
    ("🤐", "Zipper Mouth"), ("🤨", "Raised Eyebrow"), ("😐", "Neutral Face"), ("🙄", "Rolling Eyes"),
    ("😬", "Grimacing Face"), ("😌", "Relieved Face"), ("😴", "Sleeping Face"), ("😷", "Face with Mask"),
    ("🤒", "Thermometer Face"), ("🤕", "Head Bandage"), ("🤢", "Nauseated Face"), ("🤧", "Sneezing Face"),
    ("🥵", "Hot Face"), ("🥶", "Cold Face"), ("🥴", "Woozy Face"), ("😵", "Dizzy Face"),
    ("🤯", "Exploding Head"), ("😎", "Cool Sunglasses"), ("🤓", "Nerd Face"), ("🧐", "Monocle Face"),
    ("😕", "Confused Face"), ("🥺", "Pleading Face"), ("😭", "Loudly Crying"), ("😱", "Screaming Fear"),
    ("😡", "Angry Face"), ("🤬", "Cursing Face"), ("😈", "Smiling Devil"), ("💀", "Skull"),
    ("👻", "Ghost"), ("👽", "Alien"), ("🤖", "Robot"), ("💩", "Pile of Poo"),
    ("🎃", "Jack-O-Lantern"), ("🙈", "See No Evil"), ("🙉", "Hear No Evil"), ("🙊", "Speak No Evil"),
]

_SPACE_SCIENCE_COMBOS: List[Tuple[str, str]] = [
    ("☀️🌍🌙", "Solar Eclipse"), ("🌍🌙☀️", "Lunar Eclipse"), ("🚀🔴👨‍🚀", "Mars Mission"),
    ("🚀🌙👣", "Moon Landing"), ("🌌🕳️", "Black Hole"), ("☄️💥🦖", "Asteroid Impact"),
    ("🪐💍", "Saturn Rings"), ("🔭✨", "Astronomy"), ("🔬🦠", "Microbiology"),
    ("⚗️💥", "Chemical Reaction"), ("🔋⚡", "Battery Power"), ("🧲🔩", "Magnetism"),
    ("🌡️🔥", "Boiling Point"), ("🌡️❄️", "Freezing Point"), ("🌱☀️💧", "Photosynthesis"),
    ("🦴🦖", "Fossil"), ("🌋🔥", "Lava Eruption"), ("🌊🌙", "Ocean Tides"),
    ("💧☁️🌧️", "Water Cycle"), ("🧬🔬", "Genetics"), ("💻🔐", "Cybersecurity"),
    ("🤖🧠", "Artificial Intelligence"), ("☁️💾", "Cloud Storage"), ("📡🌐", "Internet"),
    ("⚡🔌", "Electricity"), ("☀️🔋", "Solar Energy"), ("🌬️⚡", "Wind Energy"),
    ("💧⚡", "Hydroelectric Power"), ("☢️⚛️", "Nuclear Energy"), ("🛰️📍", "GPS Navigation"),
    ("📱🎙️", "Voice Assistant"), ("🎮🕶️", "Virtual Reality"), ("🚗🤖", "Self-Driving Car"),
    ("💊💉", "Vaccination"), ("❤️🩺", "Cardiology"), ("🧠⚡", "Neuroscience"),
    ("🌍🔥", "Global Warming"), ("🌳💨", "Oxygen Production"), ("🌋🪨", "Igneous Rock"),
    ("🌧️⚡🌈", "Storm to Rainbow"), ("🧪🌡️", "Lab Experiment"), ("📐📏", "Geometry"),
]

_EXTRA_SYMBOLS: List[Tuple[str, str]] = [
    ("♾️", "Infinity"), ("♻️", "Recycling"), ("⚠️", "Warning Sign"), ("⛔", "No Entry"),
    ("🚫", "Prohibited"), ("☢️", "Radioactive"), ("☣️", "Biohazard"), ("☮️", "Peace Symbol"),
    ("☯️", "Yin Yang"), ("⚛️", "Atom Symbol"), ("✝️", "Cross"), ("☪️", "Star and Crescent"),
    ("🕉️", "Om Symbol"), ("☸️", "Dharma Wheel"), ("✡️", "Star of David"), ("🆔", "ID Card"),
    ("🆘", "SOS Signal"), ("🏧", "ATM Machine"), ("📶", "Signal Bars"), ("🔋", "Battery Full"),
    ("💯", "One Hundred"), ("💢", "Anger Symbol"), ("💥", "Collision"), ("💫", "Dizzy Star"),
    ("💬", "Speech Bubble"), ("💭", "Thought Bubble"), ("💤", "Sleep Zzz"), ("🔇", "Muted"),
    ("🔔", "Notification Bell"), ("🔕", "Muted Bell"), ("🏳️", "White Flag"), ("🏴‍☠️", "Pirate Flag"),
    ("🏁", "Checkered Flag"), ("🚩", "Red Flag"), ("📌", "Pinned Item"), ("🔖", "Bookmark"),
    ("🆕", "New Badge"), ("🆓", "Free Badge"), ("🆘", "Emergency"), ("✅", "Check Mark"),
    ("❌", "Cross Mark"), ("❓", "Question Mark"), ("❗", "Exclamation Mark"), ("➕", "Plus Sign"),
    ("➖", "Minus Sign"), ("✖️", "Multiply Sign"), ("➗", "Divide Sign"), ("💲", "Dollar Sign"),
]

_EVERYDAY_COMBOS: List[Tuple[str, str]] = [
    ("🍞🧈", "Bread and Butter"), ("🥛🍪", "Milk and Cookies"), ("🍔🍟", "Burger and Fries"),
    ("☕🍩", "Coffee and Donut"), ("🥞🍯", "Pancakes and Honey"), ("🍝🧀", "Pasta and Cheese"),
    ("🌮🌶️", "Spicy Taco"), ("🍦🍓", "Strawberry Ice Cream"), ("🍉☀️", "Summer Watermelon"),
    ("🍎🥧", "Apple Pie"), ("🍌🍞", "Banana Bread"), ("🥑🍞", "Avocado Toast"),
    ("🍟🍅", "Fries and Ketchup"), ("🍿🥤", "Cinema Snacks"), ("🍵🍪", "Tea Time"),
    ("🥥🌴", "Tropical Coconut"), ("🍋💧", "Fresh Lemon Water"), ("🥭🍦", "Mango Ice Cream"),
    ("🍕🥤", "Pizza Night"), ("🥗🥑", "Avocado Salad"), ("🍳🍞", "Toast and Egg"),
    ("🍚🍛", "Rice and Curry"), ("🍇🧀", "Cheese Board"), ("🍯🍋", "Honey Lemon"),
    ("🍫🥛", "Chocolate Milk"), ("🍓🍰", "Strawberry Cake"), ("🥕🍰", "Carrot Cake"),
    ("🍑🍵", "Peach Tea"), ("🍍🍕", "Pineapple Pizza"), ("🌶️🍜", "Spicy Noodles"),
    ("🧊☕", "Iced Coffee"), ("🧋🍓", "Strawberry Boba"), ("🍌🥛", "Banana Smoothie"),
    ("🥒🍋", "Cucumber Detox"), ("🌽🧈", "Buttered Corn"), ("🥔🍟", "Potato Chips"),
    ("🧅💍", "Onion Rings"), ("🧀🥪", "Grilled Cheese"),
    ("🧄🍞", "Garlic Bread"), ("🍳🥓", "Bacon and Eggs"), ("🍎🍏", "Mixed Apples"),
    ("🍊🧃", "Orange Juice"), ("🥭🧃", "Mango Juice"), ("🍇🧃", "Grape Juice"),
    ("🍉🧃", "Watermelon Juice"), ("🍍🧃", "Pineapple Juice"), ("🥥💧", "Coconut Water"),
    ("☕🧊", "Cold Brew"), ("🎂🎉", "Birthday Party"), ("🎈🎊", "Celebration"),
    ("📚☕", "Study Time"), ("🎧🚶", "Music Walk"), ("🛌📱", "Scrolling in Bed"),
    ("🚗🎶", "Car Karaoke"), ("🏖️😎", "Beach Chill"), ("⛰️📸", "Hilltop View"),
    ("🌧️☕", "Rainy Day Coffee"), ("🌙🎧", "Late Night Music"), ("💻☕", "Coding Fuel"),
    ("🎨🖌️", "Art Studio"), ("🏊☀️", "Pool Day"), ("⚽🏆", "Championship Win"),
    ("🏏🔥", "Big Six"), ("🎯🥇", "First Place"), ("📦✨", "Unboxing"),
    ("🛍️💳", "Online Shopping"), ("🧹🏠", "Weekend Cleaning"), ("🌻🐝", "Pollination"),
    ("🐝🌺", "Nectar Hunt"), ("🐦🏠", "Birdhouse"), ("🐢🌊", "Sea Turtle"),
    ("🐧❄️", "Antarctica"), ("🐫🏜️", "Desert Safari"), ("🐋🌊", "Deep Ocean"),
    ("🦁🌿", "African Savanna"), ("🐼🎋", "Bamboo Forest"), ("🐨🌳", "Eucalyptus Tree"),
    ("🦘🏜️", "Australian Outback"), ("🦌❄️", "Winter Forest"), ("🦈🌊", "Shark Attack"),
    ("🦅⛰️", "Mountain Eagle"), ("🦉🌙", "Night Owl"), ("🐸🌧️", "Monsoon Frog"),
    ("🔥🏕️", "Bonfire"), ("🌈☀️", "After the Rain"), ("❄️🎄", "White Christmas"),
    ("🍂☕", "Autumn Brew"), ("🌸📸", "Sakura Season"), ("🎓🥳", "Convocation"),
]


def _build_emoji_bank() -> List[EmojiPuzzle]:
    rng = _random.Random("quizora_emoji_1000")
    out: List[EmojiPuzzle] = []
    seen_clues: set = set()

    def _add_group(items: List[Tuple[str, str]]) -> None:
        # Deduplicate pairs while preserving order
        clean: List[Tuple[str, str]] = []
        local_clues = set()
        for emoji, ans in items:
            if emoji in seen_clues or emoji in local_clues or not emoji.strip():
                continue
            local_clues.add(emoji)
            clean.append((emoji, ans))
        # Build unique answer pool from same category
        all_answers: List[str] = []
        seen_ans = set()
        for _, a in clean:
            if a not in seen_ans:
                seen_ans.add(a)
                all_answers.append(a)
        if len(all_answers) < 4:
            return
        for emoji, ans in clean:
            distractors_pool = [a for a in all_answers if a != ans]
            distractors = rng.sample(distractors_pool, 3)
            opts = [ans] + distractors
            rng.shuffle(opts)
            seen_clues.add(emoji)
            out.append((f"Decode: {emoji}", opts, opts.index(ans)))

    for group in (
        _CURATED_MOVIES,
        _CURATED_PHRASES,
        _ANIMALS,
        _FOOD_DRINK,
        _COUNTRIES,
        _COUNTRIES_COMBO,
        _SPORTS,
        _PROFESSIONS,
        _VEHICLES,
        _NATURE_WEATHER,
        _TECH_OBJECTS,
        _PLACES_MUSIC,
        _CLOTHES_BODY,
        _MOODS_FACES,
        _SPACE_SCIENCE_COMBOS,
        _EXTRA_SYMBOLS,
        _EVERYDAY_COMBOS,
    ):
        _add_group(group)

    return out


EMOJI_PUZZLES: List[EmojiPuzzle] = _build_emoji_bank()
