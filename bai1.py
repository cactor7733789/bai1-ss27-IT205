from abc import ABC, abstractmethod


def format_vnd(amount: int) -> str:
    return f"{amount:,} VND"


def _normalize_name(raw_name: str) -> str:
    return " ".join(raw_name.strip().split()).upper()


def parse_int_amount(raw: str) -> int:
    cleaned = raw.strip().replace(",", "").replace(".", "").replace("_", "")
    if cleaned == "":
        raise ValueError("Empty amount")
    return int(cleaned)


class BaseAccount(ABC):
    bank_name = "Vietcombank"

    def __init__(self, account_number: str, owner_name: str, initial_balance: int = 0) -> None:
        if not self.validate_account_number(account_number):
            raise ValueError("Số tài khoản không hợp lệ! Phải gồm đúng 10 chữ số.")

        if initial_balance is None:
            raise ValueError("Initial balance is required.")

        if not isinstance(initial_balance, int):
            raise TypeError("Initial balance must be an integer (VND).")

        self._account_number = account_number
        self.owner_name = owner_name
        self.__balance = initial_balance

    @property
    def balance(self) -> int:
        return self.__balance

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def owner_name(self) -> str:
        return self._owner_name

    @owner_name.setter
    def owner_name(self, value: str) -> None:
        if not isinstance(value, str) or value.strip() == "":
            raise ValueError("Owner name must be a non-empty string.")
        self._owner_name = _normalize_name(value)

    def _change_balance(self, delta: int) -> None:
        if not isinstance(delta, int):
            raise TypeError("Balance delta must be int (VND).")
        self.__balance += delta

    @abstractmethod
    def deposit(self, amount: int) -> int:
        raise NotImplementedError

    @abstractmethod
    def withdraw(self, amount: int) -> int:
        raise NotImplementedError

    def __add__(self, other: object) -> int:
        if not isinstance(other, BaseAccount):
            return NotImplemented
        return self.balance + other.balance

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, BaseAccount):
            return NotImplemented
        return self.balance < other.balance

    @staticmethod
    def validate_account_number(account_number: str) -> bool:
        return isinstance(account_number, str) and account_number.isdigit() and len(account_number) == 10

    @classmethod
    def update_bank_name(cls, new_name: str) -> None:
        if not isinstance(new_name, str) or new_name.strip() == "":
            raise ValueError("Bank name must be a non-empty string.")
        BaseAccount.bank_name = new_name.strip()


class SavingsAccount(BaseAccount):
    def __init__(
        self,
        account_number: str,
        owner_name: str,
        interest_rate: float,
        initial_balance: int = 0,
    ) -> None:
        super().__init__(account_number, owner_name, initial_balance=initial_balance)
        if not isinstance(interest_rate, (int, float)):
            raise TypeError("Interest rate must be a number.")
        if interest_rate < 0:
            raise ValueError("Interest rate must be >= 0.")
        self.interest_rate = float(interest_rate)

    def deposit(self, amount: int) -> int:
        if amount <= 0:
            raise ValueError("Deposit amount must be > 0.")
        self._change_balance(amount)
        return 0

    def withdraw(self, amount: int) -> int:
        if amount <= 0:
            raise ValueError("Withdraw amount must be > 0.")

        penalty = (amount * 2) // 100
        total = amount + penalty

        if self.balance < total:
            raise ValueError("Số dư không đủ để rút (bao gồm phí phạt).")

        self._change_balance(-total)
        return penalty

    def apply_interest(self) -> int:
        interest = int(self.balance * self.interest_rate)
        if interest <= 0:
            return 0
        self._change_balance(interest)
        return interest


class CreditAccount(BaseAccount):
    def __init__(
        self,
        account_number: str,
        owner_name: str,
        credit_limit: int,
        initial_balance: int = 0,
    ) -> None:
        super().__init__(account_number, owner_name, initial_balance=initial_balance)

        if not isinstance(credit_limit, int):
            raise TypeError("Credit limit must be int (VND).")
        if credit_limit <= 0:
            raise ValueError("Credit limit must be > 0.")
        self.credit_limit = credit_limit

        if self.balance < -self.credit_limit:
            raise ValueError("Initial balance vượt quá hạn mức tín dụng.")

    def deposit(self, amount: int) -> int:
        if amount <= 0:
            raise ValueError("Deposit amount must be > 0.")
        self._change_balance(amount)
        return 0

    def withdraw(self, amount: int) -> int:
        if amount <= 0:
            raise ValueError("Withdraw amount must be > 0.")

        if self.balance - amount < -self.credit_limit:
            raise ValueError("Vượt quá hạn mức thấu chi cho phép")

        self._change_balance(-amount)
        return 0


class DigitalPremiumMixin:
    def cashback_reward(self, amount: int) -> int:
        if amount > 5_000_000:
            reward = (amount * 1) // 100
            if hasattr(self, "_change_balance"):
                self._change_balance(reward)
            return reward
        return 0


class HybridAccount(SavingsAccount, DigitalPremiumMixin):
    def deposit(self, amount: int) -> int:
        super().deposit(amount)
        return self.cashback_reward(amount)


class VNPayGateway:
    def execute_pay(self, account: BaseAccount, amount: int) -> None:
        print(f"[Hệ thống VNPay]: Đang kết nối tới tài khoản {account.account_number}...")
        account.withdraw(amount)


class ViettelMoneyGateway:
    def execute_pay(self, account: BaseAccount, amount: int) -> None:
        print(f"[Hệ thống Viettel Money]: Đang kết nối tới tài khoản {account.account_number}...")
        account.withdraw(amount)


def process_payment(payment_gateway: object, account: BaseAccount, amount: int) -> bool:
    try:
        payment_gateway.execute_pay(account, amount)
    except AttributeError:
        print("Cổng thanh toán không hợp lệ hoặc chưa được tích hợp.")
        return False
    except Exception as exc:
        print(f"Thanh toán thất bại: {exc}")
        return False

    print("Xác thực thanh toán bằng Duck Typing thành công!")
    print(f"Tài khoản đã thanh toán hóa đơn giá trị: {format_vnd(amount)}.")
    print(f"Số dư mới: {format_vnd(account.balance)}.")
    return True


def _choose_account(accounts: list[BaseAccount]) -> BaseAccount | None:
    if not accounts:
        return None

    print("--- DANH SÁCH TÀI KHOẢN TRONG HỆ THỐNG ---")
    for idx, acc in enumerate(accounts, start=1):
        print(f"{idx}. {acc.account_number} | {acc.owner_name} | {acc.__class__.__name__} | {format_vnd(acc.balance)}")

    raw = input("Chọn tài khoản (nhập STT hoặc số tài khoản 10 chữ số): ").strip()
    if raw.isdigit() and len(raw) == 10:
        for acc in accounts:
            if acc.account_number == raw:
                return acc
        print("Không tìm thấy số tài khoản trong danh sách.")
        return None

    try:
        idx = int(raw)
    except ValueError:
        print("Lựa chọn không hợp lệ.")
        return None

    if not (1 <= idx <= len(accounts)):
        print("STT không hợp lệ.")
        return None

    return accounts[idx - 1]


def _input_positive_amount(prompt: str) -> int:
    while True:
        raw = input(prompt)
        try:
            amount = parse_int_amount(raw)
            if amount <= 0:
                raise ValueError
            return amount
        except (ValueError, TypeError):
            print("Số tiền không hợp lệ. Vui lòng nhập số nguyên dương (ví dụ: 1000000 hoặc 1,000,000).")


def _input_float(prompt: str) -> float:
    while True:
        raw = input(prompt).strip().replace("%", "")
        try:
            value = float(raw)
            return value
        except ValueError:
            print("Giá trị không hợp lệ. Vui lòng nhập số (ví dụ: 0.06).")


def _print_account_info(account: BaseAccount) -> None:
    print("--- THÔNG TIN TÀI KHOẢN HIỆN TẠI ---")
    print(f"Loại tài khoản: {account.__class__.__name__}")
    print(f"Ngân hàng: {account.bank_name}")
    print(f"Số tài khoản: {account.account_number}")
    print(f"Chủ tài khoản: {account.owner_name}")
    print(f"Số dư: {format_vnd(account.balance)}")

    if isinstance(account, SavingsAccount):
        print(f"Lãi suất: {account.interest_rate * 100:.1f}% / năm")
    if isinstance(account, CreditAccount):
        print(f"Hạn mức tín dụng: {format_vnd(account.credit_limit)}")

    print("--- MRO (Method Resolution Order) ---")
    for cls in account.__class__.mro():
        print(f"- {cls.__name__}")


def main() -> None:
    accounts: list[BaseAccount] = []
    current_account: BaseAccount | None = None

    while True:
        print("\n===== VIETCOMBANK DIGIBANK PRO SIMULATOR =====")
        print("1. Mở tài khoản mới (Chọn loại tài khoản)")
        print("2. Xem thông tin & Kiểm tra thứ tự kế thừa (MRO)")
        print("3. Giao dịch Nạp / Rút tiền & Tính điểm thưởng (Đa hình)")
        print("4. Tích lũy / Áp dụng lãi suất định kỳ")
        print("5. Kiểm tra tính năng gộp tài khoản & So sánh (Overloading)")
        print("6. Thanh toán hóa đơn qua Cổng trung gian (Duck Typing)")
        print("7. Thoát chương trình")
        print("==============================================")

        choice = input("Chọn chức năng (1-7): ").strip()

        if choice == "1":
            print("--- CHỌN LOẠI TÀI KHOẢN ---")
            print("1. Savings Account (Tài khoản Tiết kiệm)")
            print("2. Credit Account (Tài khoản Tín dụng)")
            print("3. Hybrid Account (Tài khoản Đa năng)")
            kind = input("Chọn loại tài khoản (1-3): ").strip()

            account_number = input("Nhập số tài khoản 10 chữ số: ").strip()
            if not BaseAccount.validate_account_number(account_number):
                print("Số tài khoản không hợp lệ! Phải gồm đúng 10 chữ số.")
                continue

            owner_name = input("Nhập tên chủ tài khoản: ")

            try:
                if kind == "1":
                    interest_rate = _input_float("Nhập lãi suất năm (ví dụ 0.05): ")
                    account = SavingsAccount(account_number, owner_name, interest_rate=interest_rate)
                    accounts.append(account)
                    current_account = account
                    print("\nMở tài khoản Tiết kiệm thành công!")
                    print(f"Chủ tài khoản: {account.owner_name}")
                    print(f"Số tài khoản: {account.account_number}")

                elif kind == "2":
                    credit_limit = _input_positive_amount("Nhập hạn mức tín dụng (VND): ")
                    account = CreditAccount(account_number, owner_name, credit_limit=credit_limit)
                    accounts.append(account)
                    current_account = account
                    print("\nMở tài khoản Tín dụng thành công!")
                    print(f"Chủ tài khoản: {account.owner_name}")
                    print(f"Số tài khoản: {account.account_number}")

                elif kind == "3":
                    interest_rate = _input_float("Nhập lãi suất năm (ví dụ 0.05): ")
                    account = HybridAccount(account_number, owner_name, interest_rate=interest_rate)
                    accounts.append(account)
                    current_account = account
                    print("\nMở tài khoản Hybrid thành công!")
                    print(f"Chủ tài khoản: {account.owner_name}")
                    print(f"Số tài khoản: {account.account_number}")
                else:
                    print("Loại tài khoản không hợp lệ.")
                    continue
            except Exception as exc:
                print(f"Không thể mở tài khoản: {exc}")
                continue

        elif choice == "2":
            if current_account is None:
                print("Hệ thống chưa có thông tin tài khoản. Vui lòng mở tài khoản ở Chức năng 1 trước.")
                continue
            _print_account_info(current_account)

        elif choice == "3":
            if current_account is None:
                print("Hệ thống chưa có tài khoản active. Vui lòng mở tài khoản ở Chức năng 1.")
                continue

            print("--- GIAO DỊCH NẠP / RÚT TIỀN ---")
            print("1. Nạp tiền")
            print("2. Rút tiền")
            action = input("Chọn giao dịch (1-2): ").strip()

            if action == "1":
                amount = _input_positive_amount("Nhập số tiền nạp: ")
                try:
                    reward = current_account.deposit(amount)
                    print("Nạp tiền thành công!")
                    if reward > 0:
                        print(f"[Ưu đãi Premium]: Bạn được hoàn tiền 1% ({format_vnd(reward)}) vào tài khoản!")
                    print(f"Số dư mới: {format_vnd(current_account.balance)}")
                except Exception as exc:
                    print(f"Nạp tiền thất bại: {exc}")

            elif action == "2":
                amount = _input_positive_amount("Nhập số tiền cần rút: ")
                try:
                    penalty = current_account.withdraw(amount)
                    if isinstance(current_account, CreditAccount) and current_account.balance < 0:
                        print("Rút tiền thành công! (Sử dụng hạn mức thấu chi)")
                    else:
                        print("Rút tiền thành công!")
                    print(f"Số tiền rút: {format_vnd(amount)}")
                    if penalty > 0:
                        print(f"Phí phạt (2%): {format_vnd(penalty)}")
                    print(f"Số dư hiện tại: {format_vnd(current_account.balance)}")
                except Exception as exc:
                    print(f"Rút tiền thất bại: {exc}")
            else:
                print("Lựa chọn không hợp lệ.")

        elif choice == "4":
            if current_account is None:
                print("Hệ thống chưa có tài khoản active. Vui lòng mở tài khoản ở Chức năng 1.")
                continue

            if not hasattr(current_account, "apply_interest"):
                print("Tính năng lãi suất không hỗ trợ cho loại tài khoản hiện tại.")
                continue

            if not isinstance(current_account, SavingsAccount):
                print("Tính năng lãi suất không hỗ trợ cho loại tài khoản hiện tại.")
                continue

            print("--- TÍNH LÃI ĐỊNH KỲ ---")
            before = current_account.balance
            interest = current_account.apply_interest()
            print(f"Số dư trước tính lãi: {format_vnd(before)}")
            print(f"Lãi suất năm: {current_account.interest_rate * 100:.1f}%")
            print(f"Tiền lãi nhận được: +{format_vnd(interest)}")
            print(f"Số dư mới sau khi cộng lãi: {format_vnd(current_account.balance)}")

        elif choice == "5":
            if current_account is None:
                print("Hệ thống chưa có tài khoản active. Vui lòng mở tài khoản ở Chức năng 1.")
                continue

            if len(accounts) < 2:
                print("Cần ít nhất 2 tài khoản trong hệ thống để thực hiện chức năng này.")
                continue

            print("--- ĐỒNG BỘ & SO SÁNH TÀI KHOẢN (OPERATOR OVERLOADING) ---")
            print(
                f"Tài khoản hiện tại (A): {current_account.owner_name} (Số dư: {format_vnd(current_account.balance)})"
            )
            print("Chọn tài khoản đối ứng (B) từ danh sách hệ thống:")
            other = _choose_account([acc for acc in accounts if acc is not current_account])
            if other is None:
                continue

            try:
                is_less = current_account < other
                total = current_account + other
            except TypeError as exc:
                print(f"Lỗi so sánh/gộp tài khoản: {exc}")
                continue

            if is_less:
                print("[Kết quả So sánh (__lt__)]: Số dư tài khoản A NHỎ HƠN số dư tài khoản B.")
            else:
                print("[Kết quả So sánh (__lt__)]: Số dư tài khoản A KHÔNG nhỏ hơn số dư tài khoản B.")

            print(f"[Kết quả Tổng hợp (__add__)]: Tổng số tiền của cả 2 tài khoản là: {format_vnd(total)}")

        elif choice == "6":
            if current_account is None:
                print("Hệ thống chưa có tài khoản active. Vui lòng mở tài khoản ở Chức năng 1.")
                continue

            print("--- THANH TOÁN HÓA ĐƠN QUA CỔNG TRUNG GIAN ---")
            print("1. Thanh toán qua VNPay")
            print("2. Thanh toán qua Viettel Money")
            print("3. (Test) Cổng không hợp lệ")
            gw_choice = input("Chọn cổng thanh toán (1-3): ").strip()

            if gw_choice == "1":
                gateway: object = VNPayGateway()
            elif gw_choice == "2":
                gateway = ViettelMoneyGateway()
            elif gw_choice == "3":
                gateway = object()
            else:
                print("Lựa chọn không hợp lệ.")
                continue

            amount = _input_positive_amount("Nhập số tiền hóa đơn: ")
            process_payment(gateway, current_account, amount)

        elif choice == "7":
            print("Cảm ơn đã trải nghiệm hệ thống Vietcombank Digibank Pro Simulator!")
            break

        else:
            print("Chức năng không hợp lệ. Vui lòng chọn 1-7.")


if __name__ == "__main__":
    main()
