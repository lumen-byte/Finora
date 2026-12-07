import sys
import os
from decimal import Decimal
from datetime import date, timedelta
import random

# Add parent dir to path so we can import backend
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.db.session import SessionLocal
from backend.app.models.user import User
from backend.app.models.account import Account, AccountType
from backend.app.models.category import Category, TransactionType
from backend.app.models.transaction import Transaction
from backend.app.services.auth_service import AuthService

# Ensure this only runs explicitly
def seed():
    print("Starting B2B database seeding...")
    db = SessionLocal()
    
    try:
        # Create Demo User (Represents the Company Admin)
        auth_service = AuthService(db)
        demo_email = "demo@finora.ai"
        user = db.query(User).filter(User.email == demo_email).first()
        if not user:
            print("Creating demo company admin...")
            from backend.app.schemas.user import UserCreate
            user = auth_service.register_user(UserCreate(
                email=demo_email,
                password="password123",
                full_name="Finora Corp Admin"
            ))
        else:
            print("Demo admin already exists.")
            existing_tx_count = db.query(Transaction).filter(Transaction.user_id == user.id).count()
            if existing_tx_count > 0 and "--force" not in sys.argv:
                print(f"Enterprise demo data already seeded ({existing_tx_count} transactions). Skipping.")
                return
            # Clear existing transactions and accounts for fresh B2B seed
            db.query(Transaction).filter(Transaction.user_id == user.id).delete()
            db.query(Account).filter(Account.user_id == user.id).delete()
            db.commit()
            print("Cleared existing personal data for fresh enterprise seed.")

        # Create Default Categories (Global)
        categories_data = [
            ("Client Revenue", TransactionType.INCOME, "💸"),
            ("Capital Injection", TransactionType.INCOME, "🏦"),
            ("Payroll", TransactionType.EXPENSE, "👥"),
            ("Software Subscriptions", TransactionType.EXPENSE, "💻"),
            ("Cloud Infrastructure", TransactionType.EXPENSE, "☁️"),
            ("Marketing Ads", TransactionType.EXPENSE, "📢"),
            ("Travel & Events", TransactionType.EXPENSE, "✈️"),
            ("Office Operations", TransactionType.EXPENSE, "🏢"),
            ("Legal & Compliance", TransactionType.EXPENSE, "⚖️"),
            ("Miscellaneous", TransactionType.EXPENSE, "📦")
        ]

        existing_cats = {cat.name: cat for cat in db.query(Category).all()}
        category_map = {}
        new_cats = []
        for name, ctype, icon in categories_data:
            cat = existing_cats.get(name)
            if not cat:
                cat = Category(name=name, type=ctype, icon=icon)
                new_cats.append(cat)
            category_map[name] = cat
        if new_cats:
            db.add_all(new_cats)
            db.flush()

        print(f"Ensured {len(categories_data)} B2B categories exist.")

        # Create Demo Departments (Accounts)
        print("Creating enterprise departments...")
        accounts_data = [
            ("Engineering", AccountType.BANK, "INR"),
            ("Human Resources", AccountType.BANK, "INR"),
            ("Marketing", AccountType.BANK, "INR"),
            ("Sales", AccountType.BANK, "INR"),
            ("Executive", AccountType.BANK, "INR")
        ]

        account_map = {}
        for name, atype, curr in accounts_data:
            acc = Account(user_id=user.id, name=name, account_type=atype, currency=curr, current_balance=Decimal("0.00"))
            account_map[name] = acc
        db.add_all(list(account_map.values()))
        db.flush()

        # Create 12 months of realistic B2B transactions atomically
        print("Creating 12 months of enterprise transactions...")
        pending_transactions = []

        def queue_tx(
            dept_name: str,
            cat_name: str,
            tx_type: TransactionType,
            amount: Decimal,
            description: str,
            merchant: str,
            tx_date: date,
            notes: str | None = None,
        ) -> None:
            acc = account_map[dept_name]
            cat = category_map[cat_name]
            multiplier = Decimal("1") if tx_type == TransactionType.INCOME else Decimal("-1")
            acc.current_balance += amount * multiplier
            pending_transactions.append(Transaction(
                user_id=user.id,
                account_id=acc.id,
                category_id=cat.id,
                type=tx_type,
                amount=amount,
                description=description,
                merchant=merchant,
                transaction_date=tx_date,
                notes=notes,
            ))

        end_date = date.today()
        start_date = end_date - timedelta(days=365)
        current_date = start_date
        last_month_date = end_date - timedelta(days=30)

        while current_date <= end_date:
            # Monthly Client Revenue (Sales Dept)
            if current_date.day == 1:
                queue_tx(
                    "Sales", "Client Revenue", TransactionType.INCOME,
                    Decimal(str(random.randint(180000, 250000))),
                    "Monthly Enterprise Retainers", "Enterprise Clients", current_date,
                )

            # Payroll (HR Dept) - 3rd of month
            if current_date.day == 3:
                queue_tx(
                    "Human Resources", "Payroll", TransactionType.EXPENSE,
                    Decimal("85000.00"),
                    "Monthly Employee Salaries", "RazorpayX Payroll", current_date,
                )

            # Cloud Infrastructure (Engineering) - 10th of month
            if current_date.day == 10:
                queue_tx(
                    "Engineering", "Cloud Infrastructure", TransactionType.EXPENSE,
                    Decimal("15000.00"),
                    "AWS Hosting & DB RDS", "Amazon Web Services", current_date,
                )

            # Marketing Subscriptions & Ads
            if current_date.day == 5:
                queue_tx(
                    "Marketing", "Marketing Ads", TransactionType.EXPENSE,
                    Decimal("12000.00"),
                    "Google Ads Campaign", "Google Ireland", current_date,
                )
            if current_date.day == 12:
                queue_tx(
                    "Marketing", "Marketing Ads", TransactionType.EXPENSE,
                    Decimal("8500.00"),
                    "LinkedIn Sponsored Content", "LinkedIn Corp", current_date,
                )

            # Engineering Software Subs
            if current_date.day == 15:
                queue_tx(
                    "Engineering", "Software Subscriptions", TransactionType.EXPENSE,
                    Decimal("2500.00"),
                    "GitHub Enterprise Licenses", "GitHub Inc", current_date,
                )

            # Office & Admin (Randomly throughout week)
            if random.random() < 0.2:
                merchants = ["WeWork", "Amazon Business", "Zoom Video", "Slack", "Figma"]
                merchant = random.choice(merchants)
                amt = Decimal(str(round(random.uniform(500.0, 4500.0), 2)))
                dept = "Executive" if merchant in ["WeWork"] else "Engineering" if merchant in ["Figma"] else "Human Resources"
                cat = "Software Subscriptions" if merchant in ["Zoom Video", "Slack", "Figma"] else "Office Operations"
                queue_tx(
                    dept, cat, TransactionType.EXPENSE,
                    amt, f"{merchant} Invoice", merchant, current_date,
                )

            # Team Travel & Offsites (Sales / Exec)
            if random.random() < 0.1:
                amt = Decimal(str(round(random.uniform(5000.0, 15000.0), 2)))
                queue_tx(
                    "Sales", "Travel & Events", TransactionType.EXPENSE,
                    amt, "Client Meeting Flights & Hotels", "MakeMyTrip Corporate", current_date,
                )

            # Anomaly Example: Massive Legal Bill (Exactly 1 month ago)
            if current_date == last_month_date:
                queue_tx(
                    "Executive", "Legal & Compliance", TransactionType.EXPENSE,
                    Decimal("150000.00"),
                    "Annual Corporate Audit & Legal Filing", "Deloitte & Touche", current_date,
                    notes="One-time audit fee.",
                )

            current_date += timedelta(days=1)

        db.add_all(pending_transactions)
        db.commit()

        print(f"Enterprise demo data seeded successfully ({len(pending_transactions)} transactions)!")
        
        for name, acc in account_map.items():
            db.refresh(acc)
            print(f"Department: {acc.name} - Budget Spend/Balance: {acc.current_balance}")
            
    except Exception as e:
        print(f"An error occurred during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed()
