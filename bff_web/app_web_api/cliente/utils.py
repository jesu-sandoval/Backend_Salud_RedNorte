def extract_results(data):
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data
