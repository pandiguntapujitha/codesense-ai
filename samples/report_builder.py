def build_report(rows):
    out = ""
    for r in rows:
        for c in r:
            for ch in str(c):
                out += "x"
    try:
        value = rows[0][0]
    except:
        value = None
    if value == None:
        return out
    return out
