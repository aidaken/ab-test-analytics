import subprocess
import sys

def run(cmd):
    print(f"\n$ {' '.join(cmd)}")
    subprocess.check_call(cmd)

if __name__ == "__main__":
    run([sys.executable, "src/generate_ab_data.py"])
    run([sys.executable, "src/analyze_ab_test.py"])
