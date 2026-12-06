import random

# ----------------------------- НАСТРОЙКИ БАЛАНСА -----------------------------
SIZE = 10                 # поле 10 x 10
START_MONEY = 200_000     # стартовый бюджет
START_WORKERS = 3         # стартовые работники
SALARY = 1_000            # зарплата одного работника за ход
HIRE_COST = 2_000         # разовая стоимость найма одного работника
BASE_TAX = 15             # базовый налог на прибыль, %
MIN_TAX, MAX_TAX = 5, 45  # границы налоговой ставки
MAX_LEVEL = 5             # максимальный уровень предприятия
EVENT_CHANCE = 0.10       # вероятность события за ход
WIN_FACTORIES = 10        # для победы нужно заводов
WIN_OFFICES = 20          # для победы нужно офисов
LOSE_STREAK = 3           # ходов подряд в минусе до банкротства
DEBT_INTEREST = 0.05      # штрафной процент на долг за ход
SELL_RETURN = 0.40        # доля вложений, возвращаемая при продаже

# cost - цена постройки, workers - нужно работников, upkeep - расходы за ход,
# income - доход за ход (1 уровень), office - считается ли офисом для победы
TYPES = {
    "1": dict(name="Завод", sym="З", cost=60_000, workers=4, upkeep=6_000,
              income=16_000, office=False, note="главный источник прибыли"),
    "2": dict(name="Офис продаж", sym="П", cost=30_000, workers=2, upkeep=2_000,
              income=7_500, office=True, note="стабильный доход"),
    "3": dict(name="Колл-центр", sym="К", cost=20_000, workers=3, upkeep=1_500,
              income=5_500, office=False,
              note="+5% за уровень к доходу офисов продаж (макс. +30%)"),
    "4": dict(name="Офис консультаций", sym="Н", cost=18_000, workers=2, upkeep=1_000,
              income=4_500, office=True, note="дешёвый, но малоприбыльный"),
    "5": dict(name="Склад", sym="С", cost=25_000, workers=2, upkeep=1_500,
              income=3_000, office=False,
              note="+8% за уровень к доходу заводов (макс. +40%)"),
    "6": dict(name="Офис аренды авто", sym="А", cost=45_000, workers=2, upkeep=4_000,
              income=11_000, office=True, note="дорогой, высокий доход"),
    "7": dict(name="Бухгалтерия", sym="Б", cost=22_000, workers=2, upkeep=1_000,
              income=0, office=False,
              note="-4 п.п. налога за уровень (макс. -20 п.п.)"),
    "8": dict(name="Юридический офис", sym="Ю", cost=28_000, workers=2, upkeep=1_500,
              income=2_000, office=True,
              note="15% за уровень отбить плохое событие (макс. 60%)"),
}


def money_fmt(x):
    return f"{int(x):,}".replace(",", " ") + " $"


def ask_int(prompt, lo, hi):
    """Спрашивает целое число в диапазоне. Пустой ввод или 0 - отмена (None)."""
    while True:
        s = input(prompt).strip()
        if s in ("", "0"):
            return None
        if s.isdigit() and lo <= int(s) <= hi:
            return int(s)
        print(f"  Введите число от {lo} до {hi} (0 или Enter - отмена).")


class Enterprise:
    def __init__(self, key):
        self.key = key
        self.level = 1
        self.invested = TYPES[key]["cost"]

    @property
    def t(self):
        return TYPES[self.key]

    def workers(self):
        return self.t["workers"] + (self.level - 1)

    def upkeep(self):
        return int(self.t["upkeep"] * (1 + 0.35 * (self.level - 1)))

    def income(self):
        return int(self.t["income"] * (1 + 0.5 * (self.level - 1)))

    def upgrade_cost(self):
        return int(self.t["cost"] * 0.6 * self.level)


class Game:
    def __init__(self):
        self.grid = [[None] * SIZE for _ in range(SIZE)]
        self.money = START_MONEY
        self.workers = START_WORKERS
        self.turn = 0
        self.total_income = 0      # всего получено с предприятий
        self.tax_extra = 0         # надбавка к налогу от событий
        self.effects = {"director": 0, "crisis": 0, "boom": 0}  # ходов осталось
        self.neg_streak = 0

    # ------------------------------ расчёты ------------------------------
    def enterprises(self):
        return [e for row in self.grid for e in row if e]

    def level_sum(self, key):
        return sum(e.level for e in self.enterprises() if e.key == key)

    def count(self, key):
        return sum(1 for e in self.enterprises() if e.key == key)

    def offices(self):
        return sum(1 for e in self.enterprises() if e.t["office"])

    def workers_needed(self):
        return sum(e.workers() for e in self.enterprises())

    def tax_rate(self):
        rate = min(MAX_TAX, BASE_TAX + self.tax_extra)
        rate -= min(20, 4 * self.level_sum("7"))
        return max(MIN_TAX, rate)

    def staffing(self):
        need = self.workers_needed()
        return min(1.0, self.workers / need) if need else 1.0

    def calc(self):
        """Считает финансовый результат одного хода."""
        factory_bonus = min(0.40, 0.08 * self.level_sum("5"))
        sales_bonus = min(0.30, 0.05 * self.level_sum("3"))
        mult = self.staffing()
        if self.effects["director"]:
            mult *= 0.75
        if self.effects["crisis"]:
            mult *= 0.65
        if self.effects["boom"]:
            mult *= 1.30
        gross = 0
        for e in self.enterprises():
            inc = e.income()
            if e.key == "1":
                inc *= 1 + factory_bonus
            elif e.key == "2":
                inc *= 1 + sales_bonus
            gross += inc
        gross = int(gross * mult)
        upkeep = sum(e.upkeep() for e in self.enterprises())
        salaries = self.workers * SALARY
        profit = gross - upkeep - salaries
        tax = int(profit * self.tax_rate() / 100) if profit > 0 else 0
        interest = int(-self.money * DEBT_INTEREST) if self.money < 0 else 0
        net = profit - tax - interest
        return dict(gross=gross, upkeep=upkeep, salaries=salaries,
                    tax=tax, interest=interest, net=net)

    # ------------------------------- вывод -------------------------------
    def show(self):
        print("\n" + "=" * 60)
        print("     " + "".join(f"{c:<4}" for c in range(1, SIZE + 1)))
        for r in range(SIZE):
            cells = ""
            for c in range(SIZE):
                e = self.grid[r][c]
                cells += f"{(e.t['sym'] + str(e.level)) if e else '·':<4}"
            print(f"{r + 1:>3}  {cells}")
        print("Обозначения: " + ", ".join(f"{t['sym']}-{t['name']}" for t in TYPES.values())
              + " (цифра - уровень)")
        print("-" * 60)
        need = self.workers_needed()
        print(f"Ход: {self.turn + 1} | Баланс: {money_fmt(self.money)} | "
              f"Налог: {self.tax_rate()}%")
        print(f"Работники: {self.workers} (нужно предприятиям: {need}, "
              f"укомплектованность: {int(self.staffing() * 100)}%)")
        print(f"Заводы: {self.count('1')}/{WIN_FACTORIES} | "
              f"Офисы: {self.offices()}/{WIN_OFFICES}")
        active = []
        if self.effects["director"]:
            active.append(f"нет директора -25% ({self.effects['director']} х.)")
        if self.effects["crisis"]:
            active.append(f"кризис -35% ({self.effects['crisis']} х.)")
        if self.effects["boom"]:
            active.append(f"рост спроса +30% ({self.effects['boom']} х.)")
        if active:
            print("Действуют эффекты: " + "; ".join(active))
        f = self.calc()
        print(f"Прогноз на ход: доход {money_fmt(f['gross'])}, расходы "
              f"{money_fmt(f['upkeep'] + f['salaries'] + f['tax'] + f['interest'])}, "
              f"итог {money_fmt(f['net'])}")
        if self.money < 0:
            print(f"!!! БАЛАНС В МИНУСЕ {self.neg_streak} ход(а) подряд. "
                  f"Банкротство на {LOSE_STREAK}-м !!!")

    def ask_cell(self):
        r = ask_int("  Строка (1-10, 0 - отмена): ", 1, SIZE)
        if r is None:
            return None
        c = ask_int("  Столбец (1-10, 0 - отмена): ", 1, SIZE)
        if c is None:
            return None
        return r - 1, c - 1

    # ------------------------------ действия ------------------------------
    def act_build(self):
        print("\nЧто строим?")
        for k, t in TYPES.items():
            print(f"  {k}. {t['name']:<18} цена {money_fmt(t['cost']):>9} | раб. {t['workers']} | "
                  f"расход {money_fmt(t['upkeep']):>7} | доход {money_fmt(t['income']):>8} | {t['note']}")
        k = ask_int("Номер (0 - отмена): ", 1, len(TYPES))
        if k is None:
            return False
        key = str(k)
        if self.money < TYPES[key]["cost"]:
            print("  Недостаточно денег.")
            return False
        cell = self.ask_cell()
        if cell is None:
            return False
        r, c = cell
        if self.grid[r][c]:
            print("  Участок занят.")
            return False
        self.grid[r][c] = Enterprise(key)
        self.money -= TYPES[key]["cost"]
        print(f"  Построено: {TYPES[key]['name']}.")
        if self.workers < self.workers_needed():
            print("  ВНИМАНИЕ: работников не хватает, все предприятия работают не в полную силу!")
        return True

    def act_upgrade(self):
        cell = self.ask_cell()
        if cell is None:
            return False
        e = self.grid[cell[0]][cell[1]]
        if not e:
            print("  Здесь пусто.")
            return False
        if e.level >= MAX_LEVEL:
            print("  Уже максимальный уровень.")
            return False
        cost = e.upgrade_cost()
        print(f"  {e.t['name']} ур. {e.level} -> {e.level + 1}: цена {money_fmt(cost)}, "
              f"+1 работник, доход и расходы вырастут.")
        if self.money < cost:
            print("  Недостаточно денег.")
            return False
        if input("  Подтвердить? (д/н): ").strip().lower() not in ("д", "y", "да"):
            return False
        self.money -= cost
        e.invested += cost
        e.level += 1
        print("  Предприятие улучшено.")
        return True

    def act_hire(self):
        n = ask_int(f"  Сколько нанять (1-4, {money_fmt(HIRE_COST)} за каждого, 0 - отмена): ", 1, 4)
        if n is None:
            return False
        if self.money < n * HIRE_COST:
            print("  Недостаточно денег.")
            return False
        self.money -= n * HIRE_COST
        self.workers += n
        print(f"  Нанято работников: {n}.")
        return True

    def act_sell(self):
        cell = self.ask_cell()
        if cell is None:
            return False
        r, c = cell
        e = self.grid[r][c]
        if not e:
            print("  Здесь пусто.")
            return False
        price = int(e.invested * SELL_RETURN)
        if input(f"  Продать {e.t['name']} за {money_fmt(price)}? (д/н): ").strip().lower() \
                not in ("д", "y", "да"):
            return False
        self.grid[r][c] = None
        self.money += price
        print("  Продано.")
        return True

    # ------------------------------ события ------------------------------
    def random_event(self):
        if random.random() >= EVENT_CHANCE:
            return
        ev = random.choice(["tax", "director", "layoff", "crisis", "subsidy", "boom"])
        print("\n*** СОБЫТИЕ ***")
        if ev in ("tax", "director", "layoff", "crisis"):
            block = min(0.60, 0.15 * self.level_sum("8"))
            if random.random() < block:
                print("Надвигались неприятности, но ваши юристы всё уладили!")
                return
        if ev == "tax":
            x = random.randint(2, 5)
            self.tax_extra += x
            print(f"Правительство повысило налоги на {x} п.п. Теперь ставка: {self.tax_rate()}%.")
        elif ev == "director":
            self.effects["director"] = 4
            print("Директор уволился! Эффективность всех предприятий -25% на 4 хода.")
        elif ev == "layoff":
            lost = min(self.workers, max(1, int(self.workers * random.uniform(0.10, 0.25))))
            self.workers -= lost
            print(f"Массовое увольнение: ушло работников - {lost}. Наймите новых!")
        elif ev == "crisis":
            self.effects["crisis"] = 5
            print("Экономический кризис! Доходы -35% на 5 ходов.")
        elif ev == "subsidy":
            s = random.randint(10, 30) * 1000
            self.money += s
            print(f"Государственная субсидия: +{money_fmt(s)}.")
        elif ev == "boom":
            self.effects["boom"] = 4
            print("Рост спроса! Доходы +30% на 4 хода.")

    # ---------------------------- конец хода ----------------------------
    def end_turn(self):
        f = self.calc()
        self.money += f["net"]
        self.total_income += f["gross"]
        self.turn += 1
        print(f"\n--- Итоги хода {self.turn} ---")
        print(f"  Доход предприятий: +{money_fmt(f['gross'])}")
        print(f"  Содержание:        -{money_fmt(f['upkeep'])}")
        print(f"  Зарплаты:          -{money_fmt(f['salaries'])}")
        print(f"  Налог:             -{money_fmt(f['tax'])}")
        if f["interest"]:
            print(f"  Проценты по долгу: -{money_fmt(f['interest'])}")
        print(f"  Итог: {money_fmt(f['net'])} | Баланс: {money_fmt(self.money)}")
        for k in self.effects:
            if self.effects[k] > 0:
                self.effects[k] -= 1
        self.random_event()
        self.neg_streak = self.neg_streak + 1 if self.money < 0 else 0

    def finish(self, text):
        print("\n" + "=" * 60)
        print(text)
        print(f"Сделано ходов: {self.turn}")
        print(f"Всего получено с предприятий: {money_fmt(self.total_income)}")
        print(f"Итоговый баланс: {money_fmt(self.money)}")
        print(f"Заводов: {self.count('1')}, офисов: {self.offices()}, "
              f"всего предприятий: {len(self.enterprises())}")
        print("=" * 60)

    def help(self):
        print(f"""
ПРАВИЛА
- За ход одно действие: построить, улучшить, нанять 1-4 работников,
  продать предприятие или пропустить ход.
- Каждый работник получает {money_fmt(SALARY)} за ход, даже если сидит без дела.
- Каждое предприятие требует работников и денег на содержание.
  Если работников меньше, чем нужно, доход ВСЕХ предприятий падает
  пропорционально, а расходы остаются полными.
- С прибыли платится налог ({BASE_TAX}% на старте). На долг начисляется {int(DEBT_INTEREST * 100)}% за ход.
- Улучшение (до {MAX_LEVEL} ур.): +50% дохода, +35% расходов, +1 работник за уровень.
- С вероятностью {int(EVENT_CHANCE * 100)}% за ход происходит случайное событие.
- ПОБЕДА: {WIN_FACTORIES} заводов и {WIN_OFFICES} офисов (офисы продаж, консультаций,
  аренды авто, юридические).
- ПОРАЖЕНИЕ: баланс в минусе {LOSE_STREAK} хода подряд.""")

    def run(self):
        print("ИГРА «УПРАВЛЕНИЕ ПРОЕКТОМ»")
        self.help()
        while True:
            self.show()
            print("\n1-Построить  2-Улучшить  3-Нанять  4-Пропустить ход  "
                  "5-Продать  6-Правила  0-Выход")
            ch = input("Ваш выбор: ").strip()
            if ch == "1":
                done = self.act_build()
            elif ch == "2":
                done = self.act_upgrade()
            elif ch == "3":
                done = self.act_hire()
            elif ch == "4":
                done = True
            elif ch == "5":
                done = self.act_sell()
            elif ch == "6":
                self.help()
                done = False
            elif ch == "0":
                self.finish("Игра завершена по вашему решению.")
                return
            else:
                done = False
            if not done:
                continue
            self.end_turn()
            if self.count("1") >= WIN_FACTORIES and self.offices() >= WIN_OFFICES:
                self.finish("ПОБЕДА! Вы построили бизнес-империю!")
                return
            if self.neg_streak >= LOSE_STREAK:
                self.finish("БАНКРОТСТВО. Баланс был в минусе 3 хода подряд.")
                return


if __name__ == "__main__":
    Game().run()
