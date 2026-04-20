from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"
    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    name          = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    is_admin      = Column(Boolean, default=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

    credentials   = relationship("ExchangeCredential", back_populates="user", cascade="all, delete")
    bot_config    = relationship("BotConfig", back_populates="user", uselist=False, cascade="all, delete")
    trades        = relationship("Trade", back_populates="user", cascade="all, delete")
    bot_states    = relationship("BotState", back_populates="user", cascade="all, delete")

class ExchangeCredential(Base):
    __tablename__ = "exchange_credentials"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), nullable=False)
    exchange       = Column(String, default="bitget")
    api_key_enc    = Column(Text)
    secret_enc     = Column(Text)
    passphrase_enc = Column(Text)
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="credentials")

class BotConfig(Base):
    __tablename__ = "bot_configs"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    symbol     = Column(String, default="BTC/USDT:USDT")
    leverage   = Column(Integer, default=5)
    allocation = Column(Float, default=0.40)
    dd_stop    = Column(Float, default=0.05)
    ma_win     = Column(Integer, default=50)
    tf_ancora  = Column(String, default="1h")
    tf_exec    = Column(String, default="15m")
    is_running = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="bot_config")

class Trade(Base):
    __tablename__ = "trades"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    ts          = Column(DateTime, default=datetime.utcnow)
    side        = Column(String)           # LONG | SHORT
    entry_price = Column(Float)
    exit_price  = Column(Float)
    qty         = Column(Float)
    pnl         = Column(Float)
    result      = Column(String)           # WIN | LOSS
    reason      = Column(String)           # ACC_INVERTIDA | DD_STOP
    exchange    = Column(String, default="bitget")
    symbol      = Column(String, default="BTC/USDT:USDT")

    user = relationship("User", back_populates="trades")

class BotState(Base):
    __tablename__ = "bot_states"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    ts          = Column(DateTime, default=datetime.utcnow)
    price       = Column(Float, default=0)
    vel_1h      = Column(Float, default=0)
    vel_15m     = Column(Float, default=0)
    acc_15m     = Column(Float, default=0)
    ma50_1h     = Column(Float, default=0)
    signal      = Column(String, default="NEUTRO")
    position    = Column(String, default="NENHUMA")
    pos_entry   = Column(Float, default=0)
    pos_qty     = Column(Float, default=0)
    pos_pnl     = Column(Float, default=0)
    balance     = Column(Float, default=0)
    pnl_day     = Column(Float, default=0)
    pnl_month   = Column(Float, default=0)
    n_trades    = Column(Integer, default=0)
    n_wins      = Column(Integer, default=0)
    status_msg  = Column(String, default="")

    user = relationship("User", back_populates="bot_states")
