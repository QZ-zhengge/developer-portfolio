import socket, struct

def query(host, port, timeout=8):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    # A2S_INFO
    s.sendto(b'\xff\xff\xff\xff\x54Source Engine Query\x00', (host, port))
    data = s.recv(1400)
    # 处理 challenge
    if data[0:4] == b'\xff\xff\xff\xff' and len(data) > 4 and data[4] == 0x41:
        challenge = data[5:9]
        # 带 challenge 重新请求: 0xFFFFFFFF 0x55 + challenge + 'Source Engine Query\0'
        s.sendto(b'\xff\xff\xff\xff\x55' + challenge + b'Source Engine Query\x00', (host, port))
        data = s.recv(1400)
    return data

def parse(data):
    i = 4
    assert data[i] == 0x49, "not A2S_INFO got %d" % data[i]
    i += 1
    def rd_str(d, p):
        end = d.index(b'\x00', p)
        return d[p:end].decode('utf-8', 'replace'), end + 1
    proto = data[i]; i += 1
    name, i = rd_str(data, i)
    mp, i = rd_str(data, i)
    folder, i = rd_str(data, i)
    game, i = rd_str(data, i)
    appid = struct.unpack_from('<H', data, i)[0]; i += 2
    players = data[i]; i += 1
    maxp = data[i]; i += 1
    bots = data[i]; i += 1
    stype = data[i]; i += 1
    env = data[i]; i += 1
    vis = data[i]; i += 1
    vac = data[i]; i += 1
    return name, mp, game, appid, players, maxp, vis

for port in (11000, 27018, 8768):
    try:
        data = query('127.0.0.1', port)
        name, mp, game, appid, players, maxp, vis = parse(data)
        print("PORT=%d NAME=%s MAP=%s GAME=%s APPID=%d PLAYERS=%d/%d VISIBILITY=%d(%s)" % (
            port, name, mp, game, appid, players, maxp, vis,
            "PRIVATE/password" if vis == 1 else "PUBLIC/no-password"))
    except Exception as e:
        print("PORT=%d FAILED: %s" % (port, e))
