import subprocess
import os

EXEC_PATH = "./ExpressionInterpreter_Mac"

tests = [
    # Arithmetic & Precedence
    ("3 + 4 * 2", "11"),
    ("(10 - 3) * (2 + 1)", "21"),
    
    # Logic & Relational
    ("5 > 3 and 2 == 2", "1"),
    ("not (4 < 2)", "1"),
    ("10 > 20 or 5 == 5", "1"),
    ("10 > 20 and 5 == 5", "0"),
    
    # Constants
    ("val = PI", "3.14159"),
    ("e_val = E", "2.71828"),
    
    # New Operators
    ("10 % 3", "1"),
    ("2 ^ 3", "8"),

    # Functions verified
    ("cosin(PI)", "-1"),
    ("power 2 3", "8"),
]

def run_test():
    # Build input string
    input_str = ""
    for cmd, expecting in tests:
        input_str += cmd + "\n"
    input_str += "exit\n"
    
    # Run process
    process = subprocess.Popen(
        [EXEC_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    stdout, stderr = process.communicate(input=input_str)
    
    print("--- RAW OUTPUT ---")
    print(stdout)
    print("--- RAW STDERR ---")
    print(stderr)
    print("------------------")
    
    # Basic Validation
    output_lines = stdout.splitlines()
    # Filter prompt
    output_lines = [l.replace("> ", "") for l in output_lines if l.strip() != ""]
    
    passes = 0
    fails = 0
    
    print("\n--- TEST RESULTS ---")
    test_idx = 0
    for line in output_lines:
        if "MiniLang" in line or "Type 'exit'" in line: continue
        if test_idx >= len(tests): break
        
        cmd, expecting = tests[test_idx]
        if expecting in line:
            print(f"[PASS] {cmd} => {line}")
            passes += 1
        else:
            # Approximate check for floats
            try:
                val = float(line.split('=')[-1].strip())
                exp = float(expecting.split('=')[-1].strip())
                if abs(val - exp) < 0.001:
                    print(f"[PASS] {cmd} => {line}")
                    passes += 1
                else:
                    print(f"[FAIL] {cmd} => Got: {line}, Expected: {expecting}")
                    fails += 1
            except:
                 print(f"[FAIL] {cmd} => Got: {line}, Expected: {expecting}")
                 fails += 1
                 
        test_idx += 1

    if fails == 0:
        print("\nALL TESTS PASSED!")
    else:
        print(f"\n{fails} TESTS FAILED.")

if __name__ == "__main__":
    run_test()
