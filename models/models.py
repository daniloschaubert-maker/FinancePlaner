from dataclasses import dataclass
from typing import Optional


@dataclass
class Category:
    id: Optional[int]
    name: str
    type: str  # 'income' or 'expense'
    color: str = '#5E81F4'


@dataclass
class Transaction:
    id: Optional[int]
    title: str
    amount: float
    type: str  # 'income' or 'expense'
    category_id: Optional[int]
    date: str
    note: Optional[str] = None
    is_recurring: bool = False
    recurring_interval: Optional[str] = None  # 'daily', 'weekly', 'monthly', 'yearly'
    created_at: Optional[str] = None


@dataclass
class Budget:
    id: Optional[int]
    category_id: int
    amount: float
    month: int
    year: int
    alert_threshold: float = 80.0
    alert_email: Optional[str] = None


@dataclass
class SavingGoal:
    id: Optional[int]
    title: str
    target_amount: float
    current_amount: float = 0.0
    deadline: Optional[str] = None
    color: str = '#5E81F4'
    created_at: Optional[str] = None


@dataclass
class Stock:
    id: Optional[int]
    ticker: str
    name: str
    quantity: float
    buy_price: float
    buy_date: Optional[str] = None
    source: str = 'manual'


@dataclass
class Settings:
    theme: str = 'dark'
    currency: str = 'EUR'
    email_alerts: bool = False
    alert_email: str = ''