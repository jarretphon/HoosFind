"""Implement connection lifecycle, bound SQL execution, and transactions here.

Select the course-required relational database and driver first. Close request
connections during Flask teardown; roll back failed transactions.
"""
