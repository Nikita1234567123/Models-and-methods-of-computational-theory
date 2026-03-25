"""Демонстрация проблемы синхронизации в распределенных системах имитационного моделирования"""

import time
import random
from dataclasses import dataclass
from typing import List, Tuple
from collections import deque


@dataclass
class Event:
    """Класс события с временной меткой"""
    time: float  # Модельное время
    sender: str  # Отправитель
    receiver: str  # Получатель
    data: str  # Данные события
    is_anti: bool = False  # Для анти-сообщений (оптимистический подход)


class LogicalProcess:
    """Логический процесс - имитация одного вычислительного узла"""

    def __init__(self, name: str, processing_delay: float = 0.1):
        self.name = name
        self.current_time = 0.0
        self.event_queue = deque()  # Очередь событий
        self.processing_delay = processing_delay  # Симуляция разной скорости узлов
        self.processed_events = []

    def receive_event(self, event: Event):
        """Получение события от другого процесса"""
        self.event_queue.append(event)
        print(f"  [{self.name}] получил событие '{event.data}' (время={event.time})")

    def process_events_bad(self) -> List[Event]:
        """
        НЕПРАВИЛЬНЫЙ режим: обрабатывает события сразу, не проверяя временные метки.
        Это приводит к нарушению каузальности (парадоксу времени).
        """
        if not self.event_queue:
            return []

        # Сортировка по времени (имитация обработки в правильном порядке)
        # Но в реальной распределенной системе сообщения могут приходить с задержкой!
        sorted_queue = sorted(self.event_queue, key=lambda e: e.time)
        event = sorted_queue[0]
        self.event_queue.remove(event)

        # Симуляция разной скорости обработки
        time.sleep(self.processing_delay)

        # Проверка нарушения каузальности
        if event.time < self.current_time:
            print(f"  !!! [{self.name}] ОШИБКА СИНХРОНИЗАЦИИ!")
            print(f"      Пришло событие из прошлого: текущее время={self.current_time}, время события={event.time}")
            print(f"      Нарушена причинно-следственная связь!")

        self.current_time = max(self.current_time, event.time)
        print(f"  [{self.name}] обработал '{event.data}' | Текущее время={self.current_time:.2f}")

        # Генерация ответного события
        if event.data == "запрос":
            response = Event(
                time=self.current_time + 0.5,
                sender=self.name,
                receiver=event.sender,
                data="ответ"
            )
            return [response]
        return []

    def process_events_good(self, other_process_time: float) -> List[Event]:
        """
        ПРАВИЛЬНЫЙ режим: консервативная синхронизация.
        Процесс не обрабатывает событие, если оно может нарушить каузальность.
        """
        if not self.event_queue:
            return []

        # Безопасное время = минимум из времени следующего события и времени другого процесса
        safe_time = min(self.event_queue[0].time, other_process_time)

        if safe_time < self.current_time:
            # Если безопасное время меньше текущего, ждем
            print(f"  [{self.name}] ожидает синхронизации (безопасное время={safe_time:.2f})")
            return []

        event = self.event_queue.popleft()

        # Симуляция обработки
        time.sleep(self.processing_delay)

        self.current_time = event.time
        print(f"  [{self.name}] (синхр.) обработал '{event.data}' | Время={self.current_time:.2f}")

        if event.data == "запрос":
            response = Event(
                time=self.current_time + 0.5,
                sender=self.name,
                receiver=event.sender,
                data="ответ"
            )
            return [response]
        return []


def run_bad_simulation():
    """Запуск НЕПРАВИЛЬНОЙ симуляции (без синхронизации)"""
    print("\n" + "=" * 60)
    print("РЕЖИМ 1: МОДЕЛИРОВАНИЕ БЕЗ СИНХРОНИЗАЦИИ (возможно нарушение каузальности)")
    print("=" * 60)

    # Создаем два логических процесса с разной скоростью
    process_a = LogicalProcess("Процесс A", processing_delay=0.05)
    process_b = LogicalProcess("Процесс B", processing_delay=0.15)  # B работает медленнее

    # Отправляем начальное событие
    initial_event = Event(time=1.0, sender="User", receiver="A", data="запрос")
    process_a.receive_event(initial_event)

    # Цикл обработки
    for step in range(8):
        print(f"\n--- Шаг {step + 1} ---")

        # Обработка процессом A
        new_events = process_a.process_events_bad()
        for e in new_events:
            process_b.receive_event(e)

        # Обработка процессом B
        new_events = process_b.process_events_bad()
        for e in new_events:
            process_a.receive_event(e)

        print(f"  Текущее время: A={process_a.current_time:.2f}, B={process_b.current_time:.2f}")


def run_good_simulation():
    """Запуск ПРАВИЛЬНОЙ симуляции (с консервативной синхронизацией)"""
    print("\n" + "=" * 60)
    print("РЕЖИМ 2: МОДЕЛИРОВАНИЕ С КОНСЕРВАТИВНОЙ СИНХРОНИЗАЦИЕЙ")
    print("=" * 60)

    process_a = LogicalProcess("Процесс A", processing_delay=0.05)
    process_b = LogicalProcess("Процесс B", processing_delay=0.15)

    initial_event = Event(time=1.0, sender="User", receiver="A", data="запрос")
    process_a.receive_event(initial_event)

    for step in range(8):
        print(f"\n--- Шаг {step + 1} ---")

        # Синхронизированная обработка с обменом информацией о времени
        new_events_a = process_a.process_events_good(process_b.current_time)
        for e in new_events_a:
            process_b.receive_event(e)

        new_events_b = process_b.process_events_good(process_a.current_time)
        for e in new_events_b:
            process_a.receive_event(e)

        print(f"  Текущее время: A={process_a.current_time:.2f}, B={process_b.current_time:.2f}")


def explain_problem():
    """Объяснение проблемы в консоли"""
    print("\n" + "=" * 60)
    print("КЛЮЧЕВЫЕ КОНЦЕПЦИИ, ДЕМОНСТРИРУЕМЫЕ В ЭТОЙ ПРОГРАММЕ")
    print("=" * 60)
    print("""
    1. ПРОБЛЕМА КАУЗАЛЬНОСТИ:
       В распределенной системе процессы работают с разной скоростью.
       Сообщение из 'прошлого' (с меньшей временной меткой) может прийти
       после того, как процесс уже обработал событие из 'будущего'.

    2. ПАРАДОКС ВРЕМЕНИ:
       Когда это происходит, нарушается причинно-следственная связь.
       В реальном мире причина всегда предшествует следствию. В 
       моделировании это правило должно соблюдаться.

    3. КОНСЕРВАТИВНАЯ СИНХРОНИЗАЦИЯ:
       Процессы не обрабатывают события, пока не получат гарантию,
       что не придет сообщение с меньшей временной меткой. Это 
       предотвращает ошибки, но может вызывать простои.

    4. ОПТИМИСТИЧЕСКАЯ СИНХРОНИЗАЦИЯ (Time Warp):
       (Расширенная версия) Процессы обрабатывают события немедленно,
       а при ошибке выполняют откат (rollback) к правильному состоянию.
    """)


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("РАСПРЕДЕЛЕННЫЕ СИСТЕМЫ ИМИТАЦИОННОГО МОДЕЛИРОВАНИЯ")
    print("Демонстрация проблем синхронизации")
    print("=" * 60)

    explain_problem()

    # Запуск неправильной симуляции
    run_bad_simulation()

    print("\n" + "=" * 60)
    print("В реальной распределенной системе такие ошибки могут привести")
    print("к НЕДОСТОВЕРНЫМ результатам моделирования!")
    print("=" * 60)

    # Запуск правильной симуляции
    run_good_simulation()

    print("\n" + "=" * 60)
    print("ВЫВОД: Для корректной работы распределенной имитационной системы")
    print("необходима синхронизация модельного времени между процессами.")
    print("Выбор алгоритма (консервативный/оптимистический) зависит от")
    print("специфики решаемой задачи.")
    print("=" * 60)