def get_insights(database_connection):
    # Function to analyze buying habits from the database
    # This function will query the database and return insights
    insights = {}
    # Example query to fetch data
    query = "SELECT category, SUM(amount) as total_spent FROM invoices GROUP BY category"
    results = database_connection.execute(query)
    
    for row in results:
        insights[row['category']] = row['total_spent']
    
    return insights

def connect_to_database(db_config):
    # Function to establish a connection to the database
    import sqlite3
    connection = sqlite3.connect(db_config['database'])
    return connection

def analyze_buying_habits(db_config):
    # Function to analyze buying habits
    connection = connect_to_database(db_config)
    insights = get_insights(connection)
    connection.close()
    return insights