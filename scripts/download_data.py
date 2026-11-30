import csv
import hashlib
import io
import urllib.request
from pathlib import Path

url = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
with urllib.request.urlopen(url, timeout=30) as response:
    raw = response.read()
if hashlib.sha256(raw).hexdigest() != "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91":
    raise ValueError("Arquivo da fonte mudou; revise sua procedência antes de continuar.")
rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))
index = rows[0].index("MonthlyCharges")
for row in rows[1:]:
    if "." not in row[index]:
        row[index] += ".0"
out = io.StringIO(newline="")
csv.writer(out, lineterminator="\n").writerows(rows)
data = out.getvalue().encode("utf-8")
if hashlib.sha256(data).hexdigest() != "a0ea74c48c1063be89a73ce3fb868593604c0129f2bf581934f04983d728b3b5":
    raise ValueError("A representação canônica não corresponde ao hash esperado.")
Path("data/WA_Fn-UseC_-Telco-Customer-Churn.csv").write_bytes(data)
