from pymysql.err import MySQLError


def claim_error(exc):
    if isinstance(exc, MySQLError) and exc.args[0] == 1644:
        return exc.args[1]
    return None
