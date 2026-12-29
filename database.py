import hashlib
import os
from datetime import datetime
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = "sqlite:///./donations.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def hash_password(password: str) -> str:
    """Hashes password with SHA-256 and constant salt."""
    salt = "web3_ngo_fraud_guard_salt_2026"
    return hashlib.sha256(f"{password}_{salt}".encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(30), nullable=False)  # "donor", "ngo", "admin"
    wallet_address = Column(String(100), nullable=True)
    is_approved = Column(Boolean, default=False)
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    campaigns = relationship("Campaign", back_populates="ngo", cascade="all, delete-orphan")
    expenses = relationship("ExpenseProof", back_populates="ngo", cascade="all, delete-orphan")
    donations = relationship("DonationTransaction", back_populates="donor")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    ngo_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    target_eth = Column(Float, default=1.0)
    raised_eth = Column(Float, default=0.0)
    wallet_address = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    ngo = relationship("User", back_populates="campaigns")
    expenses = relationship("ExpenseProof", back_populates="campaign", cascade="all, delete-orphan")
    donations = relationship("DonationTransaction", back_populates="campaign", cascade="all, delete-orphan")


class ExpenseProof(Base):
    __tablename__ = "expense_proofs"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True)
    ngo_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)  # In USD
    vendor_name = Column(String(200), nullable=False)
    vendor_code = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    file_filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)  # SHA-256
    file_path = Column(String(255), nullable=False)
    risk_score = Column(Float, nullable=False)  # 0.0 - 100.0%
    risk_factors = Column(Text, nullable=True)
    status = Column(
        String(50),
        nullable=False,
        default="FLAGGED_FOR_ADMIN"
    )  # "AUTO_APPROVED", "FLAGGED_FOR_ADMIN", "REJECTED_DUPLICATE", "ADMIN_APPROVED", "ADMIN_REJECTED"
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    ngo = relationship("User", back_populates="expenses")
    campaign = relationship("Campaign", back_populates="expenses")


class DonationTransaction(Base):
    __tablename__ = "donation_transactions"

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    donor_address = Column(String(100), nullable=False)
    recipient_address = Column(String(100), nullable=False)
    amount_eth = Column(Float, nullable=False)
    tx_hash = Column(String(120), unique=True, index=True, nullable=False)
    network = Column(String(50), default="Sepolia")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    donor = relationship("User", back_populates="donations")
    campaign = relationship("Campaign", back_populates="donations")


def get_db():
    """Dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Creates database tables and seeds the admin and sample initial data."""
    Base.metadata.create_all(bind=engine)
    
    # Ensure is_banned column exists in SQLite
    try:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_banned BOOLEAN DEFAULT 0"))
            conn.commit()
            print("[DB Migration] Added is_banned column to users.")
    except Exception:
        pass  # Column already exists

    db = SessionLocal()
    try:
        # Check if admin exists
        admin = db.query(User).filter(User.email == "admin@system.com").first()
        if not admin:
            admin_user = User(
                name="System Administrator",
                email="admin@system.com",
                password_hash=hash_password("admin123"),
                role="admin",
                wallet_address="0x0000000000000000000000000000000000000000",
                is_approved=True,
            )
            db.add(admin_user)
            db.commit()
            print("[DB] Initialized default admin: admin@system.com / admin123")

        # Seed sample verified NGO if none exists
        demo_ngo = db.query(User).filter(User.email == "greenearth@ngo.org").first()
        if not demo_ngo:
            demo_ngo = User(
                name="GreenEarth Relief Global",
                email="greenearth@ngo.org",
                password_hash=hash_password("ngo123"),
                role="ngo",
                wallet_address="0x71C836066B324DeD011f01F0bF73e5B054Af8e05",
                is_approved=True,
            )
            db.add(demo_ngo)
            db.commit()
            db.refresh(demo_ngo)

            # Add demo campaign
            demo_campaign = Campaign(
                ngo_id=demo_ngo.id,
                title="Clean Water & Solar Wells Initiative",
                description="Deploying solar-powered water purification units and smart borewells for drought-impacted communities.",
                target_eth=2.5,
                raised_eth=0.45,
                wallet_address="0x71C836066B324DeD011f01F0bF73e5B054Af8e05",
                is_active=True
            )
            db.add(demo_campaign)
            db.commit()
            print("[DB] Seeded demo NGO and campaign.")

        # Seed pending demo NGO
        pending_ngo = db.query(User).filter(User.email == "hopeshelter@ngo.org").first()
        if not pending_ngo:
            pending_ngo = User(
                name="Hope Shelter Foundation",
                email="hopeshelter@ngo.org",
                password_hash=hash_password("hope123"),
                role="ngo",
                wallet_address="0x28C6c06298d514Db089934071355E5743bf21d60",
                is_approved=False,  # Needs admin approval
            )
            db.add(pending_ngo)
            db.commit()
            print("[DB] Seeded pending NGO: hopeshelter@ngo.org")

        # Seed demo donor
        demo_donor = db.query(User).filter(User.email == "donor@web3.com").first()
        if not demo_donor:
            demo_donor = User(
                name="Alice Web3 Philanthropist",
                email="donor@web3.com",
                password_hash=hash_password("donor123"),
                role="donor",
                wallet_address="0x90F79bf6EB2c4f870365E785982E1f101E93b906",
                is_approved=True,
            )
            db.add(demo_donor)
            db.commit()
            print("[DB] Seeded demo donor: donor@web3.com")

        # Seed exact credentials matching screenshot placeholders
        screenshot_donor = db.query(User).filter(User.email == "donor@test.com").first()
        if not screenshot_donor:
            screenshot_donor = User(
                name="Test Donor",
                email="donor@test.com",
                password_hash=hash_password("1234"),
                role="donor",
                wallet_address="0x90F79bf6EB2c4f870365E785982E1f101E93b906",
                is_approved=True,
            )
            db.add(screenshot_donor)
            db.commit()
            print("[DB] Seeded screenshot donor: donor@test.com / 1234")

        screenshot_ngo = db.query(User).filter(User.email == "ngo@test.com").first()
        if not screenshot_ngo:
            screenshot_ngo = User(
                name="Test NGO Charity",
                email="ngo@test.com",
                password_hash=hash_password("1234"),
                role="ngo",
                wallet_address="0x71C836066B324DeD011f01F0bF73e5B054Af8e05",
                is_approved=True,
            )
            db.add(screenshot_ngo)
            db.commit()
            print("[DB] Seeded screenshot NGO: ngo@test.com / 1234")

        screenshot_admin = db.query(User).filter(User.email == "admin@test.com").first()
        if not screenshot_admin:
            screenshot_admin = User(
                name="Admin Test",
                email="admin@test.com",
                password_hash=hash_password("1234"),
                role="admin",
                wallet_address="0x0000000000000000000000000000000000000000",
                is_approved=True,
            )
            db.add(screenshot_admin)
            db.commit()
            print("[DB] Seeded screenshot admin: admin@test.com / 1234")

    except Exception as e:
        print(f"[DB Error during initialization] {e}")
        db.rollback()
    finally:
        db.close()
