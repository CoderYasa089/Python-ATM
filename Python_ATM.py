import tkinter as tk
from tkinter import messagebox, simpledialog, Toplevel
import pickle
import os
import re
from datetime import datetime

# Custom Exceptions
class AuthenticationError(Exception):
    pass

class InsufficientFundsError(Exception):
    pass

class InvalidAmountError(Exception):
    pass

DATA_FILE = "accounts.pkl"

# Account Class
class Account:
    def __init__(self, account_number, pin, balance=0):
        self.account_number = account_number
        self._pin = str(pin)
        self._balance = float(balance)
        self.history = []
        self._add_to_history("Account created.")

    def _add_to_history(self, transaction_details):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.history.append(f"{timestamp} - {transaction_details}")

    def check_pin(self, pin):
        if str(pin) != self._pin:
            raise AuthenticationError("Incorrect PIN! Access Denied.")
        return True

    def get_balance(self):
        return self._balance

    def get_history(self):
        return self.history

    def deposit(self, amount):
        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive.")
        self._balance += amount
        self._add_to_history(f"Deposited: ₹{amount:.2f}")
        return self.get_balance()

    def withdraw(self, amount):
        if amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive.")
        if amount > self._balance:
            raise InsufficientFundsError("Insufficient Balance.")
        self._balance -= amount
        self._add_to_history(f"Withdrew: ₹{amount:.2f}")
        return self.get_balance()

    def change_pin(self, new_pin):
        if re.fullmatch(r"\d{4}", new_pin):
            self._pin = new_pin
            self._add_to_history("PIN changed successfully.")
            return True
        else:
            raise ValueError("Invalid PIN format. Must be 4 digits.")

# Data Persistence
def load_accounts():
    if not os.path.exists(DATA_FILE):
        accounts = {
            "1001": Account("1001", "1234", 5000),
            "1002": Account("1002", "5678", 8000),
            "1003": Account("1003", "1111", 10000)
        }
        save_accounts(accounts)
        return accounts
    try:
        with open(DATA_FILE, 'rb') as f:
            return pickle.load(f)
    except (IOError, EOFError):
        return {}

def save_accounts(accounts_data):
    with open(DATA_FILE, 'wb') as f:
        pickle.dump(accounts_data, f)

# Main Tkinter App
class ATMApp(tk.Tk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.accounts = load_accounts()
        self.current_account = None

        self.title("Python ATM")
        self.geometry("400x400")

        container = tk.Frame(self)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (LoginFrame, MainMenuFrame):
            page_name = F.__name__
            frame = F(parent=container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginFrame")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()

    def on_closing(self):
        save_accounts(self.accounts)
        self.destroy()

    def logout(self):
        self.current_account = None
        self.show_frame("LoginFrame")
        self.frames["LoginFrame"].acc_no_entry.delete(0, 'end')
        self.frames["LoginFrame"].pin_entry.delete(0, 'end')

# Login Screen
class LoginFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        label = tk.Label(self, text="Welcome to Python ATM", font=("Arial", 18))
        label.pack(pady=20)

        tk.Label(self, text="Account Number:").pack(pady=5)
        self.acc_no_entry = tk.Entry(self)
        self.acc_no_entry.pack(pady=5)

        tk.Label(self, text="PIN:").pack(pady=5)
        self.pin_entry = tk.Entry(self, show="*")
        self.pin_entry.pack(pady=5)

        login_btn = tk.Button(self, text="Login", command=self.attempt_login)
        login_btn.pack(pady=20)

    def attempt_login(self):
        acc_no = self.acc_no_entry.get()
        pin = self.pin_entry.get()
        try:
            if acc_no in self.controller.accounts:
                account = self.controller.accounts[acc_no]
                account.check_pin(pin)
                self.controller.current_account = account
                self.controller.show_frame("MainMenuFrame")
            else:
                raise AuthenticationError("Account not found.")
        except AuthenticationError as e:
            messagebox.showerror("Login Failed", str(e))

# Main Menu
class MainMenuFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        label = tk.Label(self, text="ATM Menu", font=("Arial", 18))
        label.pack(pady=20)

        button_config = {"width": 25, "pady": 5}
        tk.Button(self, text="Check Balance", **button_config, command=self.check_balance).pack()
        tk.Button(self, text="Deposit Money", **button_config, command=self.deposit).pack()
        tk.Button(self, text="Withdraw Money", **button_config, command=self.withdraw).pack()
        tk.Button(self, text="Fund Transfer", **button_config, command=self.transfer).pack()
        tk.Button(self, text="Transaction History", **button_config, command=self.show_history).pack()
        tk.Button(self, text="Change PIN", **button_config, command=self.change_pin).pack()
        tk.Button(self, text="Logout", **button_config, command=self.controller.logout).pack(pady=20)

    def get_amount(self, title, prompt):
        amount_str = simpledialog.askstring(title, prompt, parent=self)
        if amount_str:
            try:
                return float(amount_str)
            except ValueError:
                messagebox.showerror("Error", "Please enter a valid number.")
        return None

    def check_balance(self):
        balance = self.controller.current_account.get_balance()
        messagebox.showinfo("Balance", f"Your current balance is: ₹{balance:.2f}")

    def deposit(self):
        amount = self.get_amount("Deposit", "Enter amount to deposit:")
        if amount is not None:
            try:
                new_balance = self.controller.current_account.deposit(amount)
                messagebox.showinfo("Success", f"Deposit successful.\nNew balance: ₹{new_balance:.2f}")
            except InvalidAmountError as e:
                messagebox.showerror("Error", str(e))

    def withdraw(self):
        amount = self.get_amount("Withdraw", "Enter amount to withdraw:")
        if amount is not None:
            try:
                new_balance = self.controller.current_account.withdraw(amount)
                messagebox.showinfo("Success", f"Withdrawal successful.\nRemaining balance: ₹{new_balance:.2f}")
            except (InsufficientFundsError, InvalidAmountError) as e:
                messagebox.showerror("Error", str(e))

    def show_history(self):
        history = self.controller.current_account.get_history()
        history_window = Toplevel(self)
        history_window.title("Transaction History")
        history_window.geometry("400x300")
        listbox = tk.Listbox(history_window)
        for item in reversed(history):
            listbox.insert(tk.END, item)
        listbox.pack(expand=True, fill="both", padx=10, pady=10)

    def change_pin(self):
        new_pin = simpledialog.askstring("Change PIN", "Enter new 4-digit PIN:", parent=self, show='*')
        if new_pin:
            try:
                self.controller.current_account.change_pin(new_pin)
                messagebox.showinfo("Success", "Your PIN has been changed successfully.")
            except ValueError as e:
                messagebox.showerror("Error", str(e))

    def transfer(self):
        target_acc_no = simpledialog.askstring("Transfer", "Enter recipient's account number:", parent=self)
    def transfer(self):
        target_acc_no = simpledialog.askstring("Transfer", "Enter recipient's account number:", parent=self)
        if not target_acc_no:
            return

        if target_acc_no not in self.controller.accounts:
            messagebox.showerror("Error", "Recipient account not found.")
            return

        if target_acc_no == self.controller.current_account.account_number:
            messagebox.showerror("Error", "Cannot transfer to your own account.")
            return

        amount = self.get_amount("Transfer", f"Enter amount to transfer to {target_acc_no}:")
        if amount is not None:
            try:
                self.controller.current_account.withdraw(amount)
                target_account = self.controller.accounts[target_acc_no]
                target_account.deposit(amount)
                self.controller.current_account._add_to_history(
                    f"Transferred ₹{amount:.2f} to {target_acc_no}"
                )
                messagebox.showinfo("Success", "Transfer successful!")
            except (InsufficientFundsError, InvalidAmountError) as e:
                messagebox.showerror("Transfer Failed", str(e))

# Run the App
if __name__ == "__main__":
    app = ATMApp()
    app.mainloop()
