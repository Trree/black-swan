import json
import time

from db.db_pool import MySQLPoolSingleton


def add_entry(values_tmp):
    conn = MySQLPoolSingleton.get_conn('100.107.167.15', 'cloud', 'SecurePass123!', 'myrss')
    table = 'feed_data'
    sql = (
        f"INSERT INTO `{table}` "
        "(id, guid, title, author, content_bin, link, date, lastSeen, hash, is_read, is_favorite, id_feed, tags, attributes) "
        "VALUES (%s, %s, %s, %s, COMPRESS(%s), %s, %s, %s, UNHEX(%s), %s, %s, %s, %s, %s) "
        "ON DUPLICATE KEY UPDATE "
        "title=VALUES(title), author=VALUES(author), content_bin=VALUES(content_bin), link=VALUES(link), "
        "date=VALUES(date), lastSeen=VALUES(lastSeen), is_read=VALUES(is_read), is_favorite=VALUES(is_favorite), "
        "tags=VALUES(tags), attributes=VALUES(attributes)"
    )

    values = (
        values_tmp['id'],
        values_tmp['guid'][:767],
        values_tmp['title'][:8192],
        values_tmp['author'][:1024],
        values_tmp['content'],
        values_tmp['link'][:16383],
        values_tmp['date'],
        values_tmp.get('lastSeen', int(time.time())),
        values_tmp['hash'],
        1 if values_tmp.get('is_read') else 0,
        1 if values_tmp.get('is_favorite') else 0,
        values_tmp['id_feed'],
        values_tmp['tags'][:2048],
        json.dumps(values_tmp.get('attributes', {}), ensure_ascii=False)
    )

    with conn.cursor() as cursor:
        cursor.execute(sql, values)
    conn.commit()
    return True

if __name__ == "__main__":
    test_entry = {
        'id': '1',
        'guid': 'test-guid-001',
        'title': 'Test Title',
        'author': 'Test Author',
        'content': 'Test Content',
        'link': 'https://example.com/test',
        'date': int(time.time()),
        'lastSeen': int(time.time()),
        'hash': 'aabbccddeeff00112233445566778899',
        'is_read': True,
        'is_favorite': False,
        'id_feed': 100,
        'tags': 'test,example',
        'attributes': {'key': 'value'}
    }

    result = add_entry(test_entry)
    print("Insert result:", result)

