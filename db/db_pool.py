import pymysql
from dbutils.pooled_db import  PooledDB


class MySQLPoolSingleton:
    _pool = None

    @classmethod
    def get_conn(cls, host, user, password, db, port=3306):
        if cls._pool is None:
            cls._pool = PooledDB(
                creator=pymysql,
                maxconnections=8,
                mincached=2,
                maxcached=5,
                blocking=True,
                host=host,
                user=user,
                password=password,
                database=db,
                port=port,
                charset='utf8mb4',
                autocommit=True
            )
        return cls._pool.connection()
