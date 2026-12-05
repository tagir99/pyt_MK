#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Консольный авиасимулятор - пошаговая игра с реалистичной физикой
Без использования ООП
"""

import math
import random
import time

# ============================================================================
# КОНСТАНТЫ И КОНФИГУРАЦИЯ
# ============================================================================

# Физические константы
GRAVITY = 9.81  # м/с²
AIR_DENSITY_SEA_LEVEL = 1.225  # кг/м³
TEMP_SEA_LEVEL = 15  # °C
TEMP_LAPSE_RATE = -0.0065  # °C/м (стандартное падение температуры с высотой)

# Типы самолётов
AIRCRAFT_TYPES = {
    "Cessna 172": {
        "wing_area": 16.2,  # м²
        "max_speed": 65,  # м/с (около 230 км/ч)
        "min_speed": 25,  # м/с (скорость сваливания)
        "fuel_capacity": 200,  # литров
        "fuel_consumption": 2.0,  # л/с при крейсерской скорости
        "max_altitude": 4500,  # м
        "max_climb_rate": 4,  # м/с
        "cl_coefficient": 0.8,  # коэффициент подъёмной силы
        "cd_coefficient": 0.03,  # коэффициент сопротивления
        "critical_aoa": 16,  # критический угол атаки (градусы)
        "weight": 1100,  # кг
    },
    "Boeing 737": {
        "wing_area": 124.6,
        "max_speed": 250,
        "min_speed": 65,
        "fuel_capacity": 20000,
        "fuel_consumption": 30.0,
        "max_altitude": 12500,
        "max_climb_rate": 15,
        "cl_coefficient": 1.2,
        "cd_coefficient": 0.02,
        "critical_aoa": 14,
        "weight": 45000,
    },
    "Fighter Jet": {
        "wing_area": 30,
        "max_speed": 400,
        "min_speed": 80,
        "fuel_capacity": 5000,
        "fuel_consumption": 80.0,
        "max_altitude": 15000,
        "max_climb_rate": 50,
        "cl_coefficient": 1.5,
        "cd_coefficient": 0.025,
        "critical_aoa": 20,
        "weight": 12000,
    }
}

# Типы погоды
WEATHER_TYPES = {
    "clear": {"name": "Ясно", "visibility": 100, "turbulence": 0, "icing_risk": 0},
    "rain": {"name": "Дождь", "visibility": 50, "turbulence": 0.2, "icing_risk": 0.1},
    "snow": {"name": "Снег", "visibility": 30, "turbulence": 0.3, "icing_risk": 0.5},
    "storm": {"name": "Гроза", "visibility": 20, "turbulence": 0.8, "icing_risk": 0.3},
    "icing": {"name": "Обледенение", "visibility": 40, "turbulence": 0.4, "icing_risk": 0.9}
}

# Размер карты
MAP_WIDTH = 20
MAP_HEIGHT = 15

# ============================================================================
# ИНИЦИАЛИЗАЦИЯ СОСТОЯНИЯ ИГРЫ
# ============================================================================

def init_game_state():
    """Инициализирует начальное состояние игры"""
    print("=" * 60)
    print("ВЫБЕРИТЕ ТИП САМОЛЁТА:")
    print("=" * 60)
    for i, (name, specs) in enumerate(AIRCRAFT_TYPES.items(), 1):
        print(f"{i}. {name}")
        print(f"   Макс. скорость: {specs['max_speed']} м/с")
        print(f"   Макс. высота: {specs['max_altitude']} м")
        print(f"   Топливо: {specs['fuel_capacity']} л")
    
    while True:
        try:
            choice = int(input("\nВаш выбор (1-3): "))
            if 1 <= choice <= 3:
                aircraft_name = list(AIRCRAFT_TYPES.keys())[choice - 1]
                break
            print("Неверный выбор!")
        except ValueError:
            print("Введите число!")
    
    aircraft = AIRCRAFT_TYPES[aircraft_name].copy()
    aircraft["name"] = aircraft_name
    
    # Начальная позиция (левый нижний угол)
    start_x, start_y = 1, 1
    # Целевой аэропорт (правый верхний угол)
    target_x, target_y = MAP_WIDTH - 2, MAP_HEIGHT - 2
    
    # Генерация карты
    game_map = generate_map(start_x, start_y, target_x, target_y)
    
    # Начальное состояние полёта
    flight_state = {
        "x": start_x,
        "y": start_y,
        "altitude": 100,  # м
        "speed": aircraft["min_speed"] + 10,  # м/с
        "heading": 45,  # градусы (0=север, 90=восток)
        "fuel": aircraft["fuel_capacity"],
        "angle_of_attack": 2,  # градусы
        "throttle": 0.7,  # 0-1
        "temperature": TEMP_SEA_LEVEL,
        "air_density": AIR_DENSITY_SEA_LEVEL,
        "weight": aircraft["weight"],
        "autopilot": False,
        "anti_icing": False,
        "turn": 0,  # -1 влево, 0 прямо, 1 вправо
        "vertical_speed": 0,  # м/с
        "distance_flown": 0,  # км
        "turns_count": 0,
        "dx_accum": 0.0,  # накопитель дробного смещения по X
        "dy_accum": 0.0   # накопитель дробного смещения по Y
    }
    
    # Погода
    weather = {
        "current": "clear",
        "next_change": random.randint(3, 8)
    }
    
    return {
        "aircraft": aircraft,
        "flight": flight_state,
        "weather": weather,
        "map": game_map,
        "target": (target_x, target_y),
        "game_over": False,
        "victory": False,
        "message": "Добро пожаловать на борт! Ваша цель - добраться до аэропорта."
    }


def generate_map(start_x, start_y, target_x, target_y):
    """Генерирует карту с ландшафтом и препятствиями"""
    game_map = []
    
    for y in range(MAP_HEIGHT):
        row = []
        for x in range(MAP_WIDTH):
            # Горы (препятствия)
            if random.random() < 0.15 and (x, y) != (start_x, start_y) and (x, y) != (target_x, target_y):
                row.append("mountain")
            # Леса
            elif random.random() < 0.2:
                row.append("forest")
            # Вода
            elif random.random() < 0.1:
                row.append("water")
            # Равнина
            else:
                row.append("plain")
        game_map.append(row)
    
    # Гарантируем стартовую и целевую точки
    game_map[start_y][start_x] = "airport"
    game_map[target_y][target_x] = "airport"
    
    return game_map

# ============================================================================
# ФИЗИКА ПОЛЁТА
# ============================================================================

def calculate_air_density(altitude):
    """Рассчитывает плотность воздуха с учётом высоты"""
    # Упрощённая барометрическая формула
    return AIR_DENSITY_SEA_LEVEL * math.exp(-altitude / 8500)


def calculate_temperature(altitude):
    """Рассчитывает температуру с учётом высоты"""
    return TEMP_SEA_LEVEL + TEMP_LAPSE_RATE * altitude


def calculate_lift(aircraft, flight, weather):
    """Рассчитывает подъёмную силу"""
    air_density = flight["air_density"]
    speed = flight["speed"]
    wing_area = aircraft["wing_area"]
    
    # Коэффициент подъёмной силы зависит от угла атаки
    aoa = flight["angle_of_attack"]
    critical_aoa = aircraft["critical_aoa"]
    
    # Линейная зависимость до критического угла
    if aoa <= critical_aoa:
        cl = aircraft["cl_coefficient"] * (aoa / critical_aoa)
    else:
        # Сваливание - резкое падение подъёмной силы
        cl = aircraft["cl_coefficient"] * 0.3
    
    # Обледенение уменьшает подъёмную силу
    if weather["current"] == "icing" and not flight["anti_icing"]:
        cl *= 0.6
    
    # L = ½ρv²SCₗ
    lift = 0.5 * air_density * speed**2 * wing_area * cl
    return lift


def calculate_drag(aircraft, flight, weather):
    """Рассчитывает силу сопротивления"""
    air_density = flight["air_density"]
    speed = flight["speed"]
    wing_area = aircraft["wing_area"]
    
    cd = aircraft["cd_coefficient"]
    
    # Погода увеличивает сопротивление
    if weather["current"] in ["rain", "snow"]:
        cd *= 1.2
    elif weather["current"] == "storm":
        cd *= 1.5
    
    # D = ½ρv²SCd
    drag = 0.5 * air_density * speed**2 * wing_area * cd
    return drag


def calculate_thrust(aircraft, flight):
    """Рассчитывает тягу двигателей"""
    max_thrust = aircraft["weight"] * GRAVITY * 1.5  # Максимальная тяга
    return max_thrust * flight["throttle"]


def update_physics(game_state):
    """Обновляет физику полёта за один тик"""
    aircraft = game_state["aircraft"]
    flight = game_state["flight"]
    weather = game_state["weather"]
    
    # Обновляем атмосферные условия
    flight["air_density"] = calculate_air_density(flight["altitude"])
    flight["temperature"] = calculate_temperature(flight["altitude"])
    
    # Рассчитываем силы
    lift = calculate_lift(aircraft, flight, weather)
    drag = calculate_drag(aircraft, flight, weather)
    thrust = calculate_thrust(aircraft, flight)  # ✅ ИСПРАВЛЕНО: было aircraft, aircraft
    weight = flight["weight"] * GRAVITY
    
    # Вертикальное движение
    vertical_force = lift - weight
    flight["vertical_speed"] = vertical_force / (flight["weight"] * 2)  # Упрощение
    flight["vertical_speed"] = max(-aircraft["max_climb_rate"], 
                                   min(aircraft["max_climb_rate"], flight["vertical_speed"]))
    
    # Турбулентность
    turbulence = WEATHER_TYPES[weather["current"]]["turbulence"]
    flight["vertical_speed"] += random.uniform(-turbulence * 5, turbulence * 5)
    
    # Изменение высоты
    flight["altitude"] += flight["vertical_speed"]
    
    # Горизонтальное движение
    net_thrust = thrust - drag
    acceleration = net_thrust / flight["weight"]
    flight["speed"] += acceleration * 0.5  # Упрощение
    
    # Ограничения скорости
    flight["speed"] = max(0, min(aircraft["max_speed"], flight["speed"]))
    
    # Проверка сваливания
    if flight["speed"] < aircraft["min_speed"] and flight["altitude"] > 0:
        flight["angle_of_attack"] += 2  # Нос задирается
        if flight["angle_of_attack"] > aircraft["critical_aoa"]:
            game_state["message"] = "⚠️ СВАЛИВАНИЕ! Самолёт теряет управление!"
    
    # Расход топлива
    fuel_consumption = aircraft["fuel_consumption"] * flight["throttle"]
    flight["fuel"] -= fuel_consumption
    
    # Обновление веса
    flight["weight"] = aircraft["weight"] * (0.7 + 0.3 * (flight["fuel"] / aircraft["fuel_capacity"]))
    
    # Изменение курса
    if flight["turn"] != 0:
        flight["heading"] = (flight["heading"] + flight["turn"] * 15) % 360
    
    # ✅ ИСПРАВЛЕНО: Движение по карте с накоплением дробного смещения
    if flight["speed"] > 10:
        # Скорость в клетках за тик (масштабируем: 50 м/с ≈ 1 клетка за 3 тика)
        cells_per_tick = flight["speed"] / 150.0
        
        dx = math.cos(math.radians(flight["heading"])) * cells_per_tick
        dy = math.sin(math.radians(flight["heading"])) * cells_per_tick
        
        # Накапливаем дробное смещение
        flight["dx_accum"] += dx
        flight["dy_accum"] += dy
        
        # Применяем движение, когда накопилась целая клетка
        if abs(flight["dx_accum"]) >= 1.0 or abs(flight["dy_accum"]) >= 1.0:
            move_x = int(flight["dx_accum"])
            move_y = int(flight["dy_accum"])
            
            new_x = flight["x"] + move_x
            new_y = flight["y"] + move_y
            
            # Границы карты
            new_x = max(0, min(MAP_WIDTH - 1, new_x))
            new_y = max(0, min(MAP_HEIGHT - 1, new_y))
            
            flight["x"] = new_x
            flight["y"] = new_y
            flight["distance_flown"] += math.sqrt(move_x**2 + move_y**2) * 0.5
            
            # Сохраняем дробный остаток
            flight["dx_accum"] -= move_x
            flight["dy_accum"] -= move_y
    
    flight["turns_count"] += 1

# ============================================================================
# ПОГОДА
# ============================================================================

def update_weather(game_state):
    """Обновляет погодные условия"""
    weather = game_state["weather"]
    weather["next_change"] -= 1
    
    if weather["next_change"] <= 0:
        # Смена погоды
        weather_types = list(WEATHER_TYPES.keys())
        # Увеличиваем вероятность плохой погоды со временем
        bad_weather_chance = min(0.7, game_state["flight"]["turns_count"] / 50)
        
        if random.random() < bad_weather_chance:
            weather["current"] = random.choice(["rain", "snow", "storm", "icing"])
        else:
            weather["current"] = "clear"
        
        weather["next_change"] = random.randint(3, 8)
        game_state["message"] = f"🌤 Погода изменилась: {WEATHER_TYPES[weather['current']]['name']}"
        
        # Обледенение
        if weather["current"] == "icing" and not game_state["flight"]["anti_icing"]:
            game_state["message"] += " ⚠️ РИСК ОБЛЕДЕНЕНИЯ!"

# ============================================================================
# ПРОВЕРКА УСЛОВИЙ
# ============================================================================

def check_game_conditions(game_state):
    """Проверяет условия победы/поражения"""
    flight = game_state["flight"]
    aircraft = game_state["aircraft"]
    target_x, target_y = game_state["target"]
    
    # Проверка столкновения с землёй
    terrain = game_state["map"][flight["y"]][flight["x"]]
    min_safe_altitude = 50 if terrain == "mountain" else 20
    
    if flight["altitude"] < min_safe_altitude and flight["speed"] > 0:
        if (flight["x"], flight["y"]) == (target_x, target_y) and flight["altitude"] < 10:
            # Успешная посадка
            game_state["victory"] = True
            game_state["game_over"] = True
            game_state["message"] = "🎉 УСПЕШНАЯ ПОСАДКА! Вы достигли аэропорта!"
        else:
            game_state["game_over"] = True
            game_state["message"] = f"💥 КРУШЕНИЕ! Вы врезались в {terrain} на высоте {flight['altitude']:.0f}м"
    
    # Проверка топлива
    if flight["fuel"] <= 0:
        game_state["game_over"] = True
        game_state["message"] = "⛽ ТОПЛИВО ЗАКОНЧИЛОСЬ! Двигатели остановились."
    
    # Проверка максимальной высоты
    if flight["altitude"] > aircraft["max_altitude"]:
        game_state["game_over"] = True
        game_state["message"] = f"📈 ПРЕВЫШЕН ПОТОЛОК! Максимальная высота: {aircraft['max_altitude']}м"
    
    # Проверка достижения цели
    if (flight["x"], flight["y"]) == (target_x, target_y) and flight["altitude"] < 100:
        game_state["victory"] = True
        game_state["game_over"] = True
        game_state["message"] = "🎉 ВЫ ДОБРАЛИСЬ ДО АЭРОПОРТА!"

# ============================================================================
# ИНТЕРФЕЙС
# ============================================================================

def display_game_state(game_state):
    """Отображает текущее состояние игры"""
    aircraft = game_state["aircraft"]
    flight = game_state["flight"]
    weather = game_state["weather"]
    target_x, target_y = game_state["target"]
    
    # Очистка экрана (имитация)
    print("\n" + "=" * 70)
    
    # Приборная панель
    print("┌" + "─" * 68 + "┐")
    print(f"│ САМОЛЁТ: {aircraft['name']:<25} ТОПЛИВО: {flight['fuel']:>6.1f} л ({flight['fuel']/aircraft['fuel_capacity']*100:>4.1f}%) │")
    print("├" + "─" * 68 + "┤")
    print(f"│ Высота: {flight['altitude']:>6.1f} м  │ Скорость: {flight['speed']:>5.1f} м/с  │ Курс: {flight['heading']:>3.0f}°        │")
    print(f"│ Угол атаки: {flight['angle_of_attack']:>4.1f}°  │ Верт. скорость: {flight['vertical_speed']:>+5.1f} м/с  │ Газ: {flight['throttle']*100:>3.0f}%       │")
    print(f"│ Температура: {flight['temperature']:>5.1f}°C │ Плотность: {flight['air_density']:.3f} кг/м³  │ Вес: {flight['weight']:>6.0f} кг │")
    print(f"│ Погода: {WEATHER_TYPES[weather['current']]['name']:<20} │ Автопилот: {'ВКЛ' if flight['autopilot'] else 'ВЫКЛ':<3} │ Антиоблед.: {'ВКЛ' if flight['anti_icing'] else 'ВЫКЛ':<3} │")
    print("└" + "─" * 68 + "┘")
    
    # Карта
    print("\n┌" + "─" * (MAP_WIDTH * 2 + 2) + "┐")
    print("│ КАРТА" + " " * (MAP_WIDTH * 2 - 4) + "│")
    print("├" + "─" * (MAP_WIDTH * 2 + 2) + "┤")
    
    for y in range(MAP_HEIGHT):
        row_str = "│"
        for x in range(MAP_WIDTH):
            if (x, y) == (flight["x"], flight["y"]):
                row_str += "✈ "
            elif (x, y) == (target_x, target_y):
                row_str += "🏁"
            else:
                terrain = game_state["map"][y][x]
                if terrain == "mountain":
                    row_str += "⛰ "
                elif terrain == "forest":
                    row_str += "🌲"
                elif terrain == "water":
                    row_str += "🌊"
                elif terrain == "airport":
                    row_str += "🛫"
                else:
                    row_str += "· "
        row_str += "│"
        print(row_str)
    
    print("└" + "─" * (MAP_WIDTH * 2 + 2) + "┘")
    print(f"Легенда: ✈ - Вы | 🏁 - Цель | ⛰ - Горы | 🌲 - Лес | 🌊 - Вода | 🛫 - Аэропорт")
    
    # Ландшафт снизу
    terrain = game_state["map"][flight["y"]][flight["x"]]
    terrain_names = {
        "mountain": "ГОРЫ (мин. высота 50м)",
        "forest": "ЛЕС (мин. высота 20м)",
        "water": "ВОДА (мин. высота 20м)",
        "plain": "РАВНИНА (мин. высота 20м)",
        "airport": "АЭРОПОРТ"
    }
    print(f"\nЛандшафт снизу: {terrain_names.get(terrain, 'Неизвестно')}")
    
    # Сообщение
    print(f"\n💬 {game_state['message']}")

def display_actions():
    """Отображает меню действий"""
    print("\n" + "=" * 70)
    print("ВЫБЕРИТЕ ДЕЙСТВИЕ:")
    print("=" * 70)
    print("1.  ↗️  Набор высоты (увеличить угол атаки)")
    print("2.  ↘️  Снижение (уменьшить угол атаки)")
    print("3.  ➡️  Поворот вправо")
    print("4.  ⬅️  Поворот влево")
    print("5.  ➡️  Выровнять курс")
    print("6.  🔼  Увеличить газ (+10%)")
    print("7.  🔽  Уменьшить газ (-10%)")
    print("8.  🚀  Максимальный газ")
    print("9.  🛑  Холостой ход")
    print("10. 🤖 Вкл/Выкл автопилот")
    print("11. ❄️  Вкл/Выкл противообледенительную систему")
    print("12. 🆘  Аварийная посадка")
    print("13. ⛽  Сбросить топливо (облегчение)")
    print("14. 📞  Запросить помощь диспетчера")
    print("15. 🔍  Проверить приборы")
    print("0.  🚪  Выйти из игры")
    print("=" * 70)

# ============================================================================
# ОБРАБОТКА ДЕЙСТВИЙ
# ============================================================================

def handle_action(game_state, action):
    """Обрабатывает действие игрока"""
    flight = game_state["flight"]
    aircraft = game_state["aircraft"]
    
    if action == 1:  # Набор высоты
        flight["angle_of_attack"] = min(aircraft["critical_aoa"], flight["angle_of_attack"] + 2)
        game_state["message"] = "↗️ Нос поднят, набор высоты..."
    
    elif action == 2:  # Снижение
        flight["angle_of_attack"] = max(-5, flight["angle_of_attack"] - 2)
        game_state["message"] = "↘️ Нос опущен, снижение..."
    
    elif action == 3:  # Поворот вправо
        flight["turn"] = 1
        game_state["message"] = "➡️ Поворот вправо..."
    
    elif action == 4:  # Поворот влево
        flight["turn"] = -1
        game_state["message"] = "⬅️ Поворот влево..."
    
    elif action == 5:  # Выровнять курс
        flight["turn"] = 0
        game_state["message"] = "➡️ Курс выровнен"
    
    elif action == 6:  # Увеличить газ
        flight["throttle"] = min(1.0, flight["throttle"] + 0.1)
        game_state["message"] = f"🔼 Газ увеличен до {flight['throttle']*100:.0f}%"
    
    elif action == 7:  # Уменьшить газ
        flight["throttle"] = max(0.0, flight["throttle"] - 0.1)
        game_state["message"] = f"🔽 Газ уменьшен до {flight['throttle']*100:.0f}%"
    
    elif action == 8:  # Максимальный газ
        flight["throttle"] = 1.0
        game_state["message"] = "🚀 Максимальный газ!"
    
    elif action == 9:  # Холостой ход
        flight["throttle"] = 0.0
        game_state["message"] = "🛑 Двигатели на холостом ходу"
    
    elif action == 10:  # Автопилот
        flight["autopilot"] = not flight["autopilot"]
        if flight["autopilot"]:
            game_state["message"] = "🤖 Автопилот ВКЛЮЧЁН - курс стабилизирован"
            flight["turn"] = 0
        else:
            game_state["message"] = "🤖 Автопилот ВЫКЛЮЧЕН"
    
    elif action == 11:  # Противообледенительная система
        flight["anti_icing"] = not flight["anti_icing"]
        if flight["anti_icing"]:
            game_state["message"] = "❄️ Противообледенительная система ВКЛЮЧЕНА"
        else:
            game_state["message"] = "❄️ Противообледенительная система ВЫКЛЮЧЕНА"
    
    elif action == 12:  # Аварийная посадка
        flight["throttle"] = 0.2
        flight["angle_of_attack"] = 5
        game_state["message"] = "🆘 АВАРИЙНАЯ ПОСАДКА! Снижаю скорость и высоту..."
    
    elif action == 13:  # Сброс топлива
        if flight["fuel"] > 100:
            flight["fuel"] -= 50
            game_state["message"] = "⛽ Сброшено 50л топлива для облегчения"
        else:
            game_state["message"] = "⛽ Недостаточно топлива для сброса"
    
    elif action == 14:  # Запрос помощи
        target_x, target_y = game_state["target"]
        dx = target_x - flight["x"]
        dy = target_y - flight["y"]
        distance = math.sqrt(dx**2 + dy**2)
        bearing = math.degrees(math.atan2(dy, dx))
        
        game_state["message"] = f"📞 Диспетчер: Курс до аэропорта {bearing:.0f}°, расстояние {distance:.1f} клеток"
    
    elif action == 15:  # Проверка приборов
        lift = calculate_lift(aircraft, flight, game_state["weather"])
        drag = calculate_drag(aircraft, flight, game_state["weather"])
        weight = flight["weight"] * GRAVITY
        
        game_state["message"] = f"🔍 Подъёмная сила: {lift:.0f}Н | Сопротивление: {drag:.0f}Н | Вес: {weight:.0f}Н"
    
    elif action == 0:  # Выход
        game_state["game_over"] = True
        game_state["message"] = "🚪 Игра завершена"
    
    # Автопилот корректирует курс к цели
    if flight["autopilot"] and action != 0:
        target_x, target_y = game_state["target"]
        dx = target_x - flight["x"]
        dy = target_y - flight["y"]
        target_heading = math.degrees(math.atan2(dy, dx))
        
        heading_diff = (target_heading - flight["heading"] + 180) % 360 - 180
        if abs(heading_diff) > 5:
            flight["turn"] = 1 if heading_diff > 0 else -1
        else:
            flight["turn"] = 0

# ============================================================================
# ГЛАВНЫЙ ИГРОВОЙ ЦИКЛ
# ============================================================================

def main():
    """Главная функция игры"""
    print("\n" + "=" * 70)
    print("✈️  КОНСОЛЬНЫЙ АВИАСИМУЛЯТОР  ✈️")
    print("=" * 70)
    print("Ваша цель: добраться до аэропорта (🏁)")
    print("Следите за приборами, высотой и погодой!")
    print("=" * 70)
    
    game_state = init_game_state()
    
    while not game_state["game_over"]:
        # Отображение состояния
        display_game_state(game_state)
        display_actions()
        
        # Ввод действия
        while True:
            try:
                action = int(input("\nВаше действие (0-15): "))
                if 0 <= action <= 15:
                    break
                print("Неверный выбор! Введите число от 0 до 15.")
            except ValueError:
                print("Введите число!")
        
        # Обработка действия
        handle_action(game_state, action)
        
        if game_state["game_over"]:
            break
        
        # Обновление физики
        update_physics(game_state)
        
        # Обновление погоды
        update_weather(game_state)
        
        # Проверка условий
        check_game_conditions(game_state)
    
    # Финальное сообщение
    display_game_state(game_state)
    print("\n" + "=" * 70)
    if game_state["victory"]:
        print("🎉 ПОЗДРАВЛЯЕМ! Вы успешно завершили полёт!")
        print(f"Пройдено расстояние: {game_state['flight']['distance_flown']:.1f} км")
        print(f"Время полёта: {game_state['flight']['turns_count']} тиков")
        print(f"Остаток топлива: {game_state['flight']['fuel']:.1f} л")
    else:
        print("💀 ИГРА ОКОНЧЕНА")
        print(f"Пройдено расстояние: {game_state['flight']['distance_flown']:.1f} км")
    print("=" * 70)


if __name__ == "__main__":
    main()
