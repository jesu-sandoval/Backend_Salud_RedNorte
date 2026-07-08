import sys

with open('api.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
#manejo de errores 
helpers = """
def forward_response(request, data):
    if isinstance(data, dict) and "error" in data:
        status_code = data.get("status_code", 400)
        try:
            status_code = int(status_code)
            if status_code < 100 or status_code > 599:
                status_code = 400
        except:
            status_code = 400
        return api.create_response(request, data, status=status_code)
    return data




def unwrap_or_error(request, data):
    if isinstance(data, dict) and "error" in data:
        status_code = data.get("status_code", 400)
        try:
            status_code = int(status_code)
            if status_code < 100 or status_code > 599:
                status_code = 400
        except:
            status_code = 400
        return api.create_response(request, data, status=status_code)
    return extract_results(data)
"""

out_lines = []
inserted_helpers = False

for line in lines:
    if 'class PacienteSchema(Schema):' in line and not inserted_helpers:
        out_lines.append(helpers)
        inserted_helpers = True 
    if 'return extract_results(res)' in line:
        line = line.replace('return extract_results(res)', 'return unwrap_or_error(request, res)')
    if 'return extract_results(data)' in line:
        line = line.replace('return extract_results(data)', 'return unwrap_or_error(request, data)')
    if 'lista = extract_results(data)' in line:
        line = line.replace('lista = extract_results(data)', 'lista = unwrap_or_error(request, data)')
    if 'res = extract_results(res)' in line:
        line = line.replace('res = extract_results(res)', 'res = unwrap_or_error(request, res)')
    if 'data = extract_results(data)' in line:
        line = line.replace('data = extract_results(data)', 'data = unwrap_or_error(request, data)')
 
        parts = line.split('return await call_service(')
        indent = parts[0] 
        if line.rstrip().endswith(')'):
            rest = line[len(indent + 'return '):].rstrip()
            line = f"{indent}return forward_response(request, {rest})\n" 

    out_lines.append(line)

with open('api.py', 'w', encoding='utf-8') as f:
    f.writelines(out_lines)
