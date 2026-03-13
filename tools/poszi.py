import json
import gzip

input_file = 'ablak_struktura.json'
output_file = 'ablak_struktura_compact.json.gz'

with open(input_file, 'r', encoding='utf-8') as f_in, \
     gzip.open(output_file, 'wt', encoding='utf-8') as f_out:
    
    data = json.load(f_in)  # Teljes betöltés (ha 16GB RAM van OK)
    json.dump(data, f_out, separators=(',', ':'))  # Whitespace-free + gzip

print("Kész: ablak_struktura_compact.json.gz")
