import subprocess

scripts = [
    "generate_customers.py",
    "generate_agencies.py",
    "generate_accounts.py",
    "generate_loans.py",
    "generate_loan_payments.py",
    "generate_transactions.py",
    "generate_digital_events.py",
    "generate_snapshots.py"
]

for script in scripts:

    print(f"Running {script}...")

    subprocess.run(
        ["python", f"generators/{script}"],
        check=True
    )

print("\nTodos os dados foram gerados corretamente!")