
"""
这是一个简单的计算器
"""
class Calculator:
    def add(self, a, b):
        return a + b
    def subtract(self, a, b):
        return a - b

if __name__ == "__main__":
    calc = Calculator()
    print(f"1 + 2 = {calc.add(1, 2)}")
    print(f"5 - 3 = {calc.subtract(5, 3)}")
