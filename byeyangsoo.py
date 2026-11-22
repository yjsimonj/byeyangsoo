import pikepdf
import multiprocessing
import sys

PDF_PATH = "손희창T 1-4회 .pdf"
found = multiprocessing.Value('b', False)

def try_range(start, end):
    for i in range(start, end):
        if found.value:
            return
        
        password = f"{i:06d}"
        
        if i % 10000 == 0:
            print(f"진행중... {password}", flush=True)
        
        try:
            with pikepdf.open(PDF_PATH, password=password):
                found.value = True
                print(f"\n✅ 암호 찾음: {password}")
                return password
        except pikepdf.PasswordError:
            continue

if __name__ == "__main__":
    cores = multiprocessing.cpu_count()
    chunk = 1000000 // cores
    print(f"코어 {cores}개로 시작...")

    with multiprocessing.Pool(cores) as pool:
        ranges = [(i * chunk, (i+1) * chunk) for i in range(cores)]
        pool.starmap(try_range, ranges)
    
    if not found.value:
        print("❌ 못 찾음")