# Version Control
# v0.1: initial version 
# ---------------------------------------------------------
# Missing:
#   
##############################################################


import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
import anvil.media
import json
import numpy as np
import pandas as pd
import datetime
import dateutil.parser
#from datetime import datetime, date, timedelta
import time
import plotly.graph_objects as go
from . import _exchange_import
from . import _ftx

# Initial setup --> to be updated
ftx_api_key = "fvnZ3Rv-hzvTPSZzy1kF34GYuJfvubXHdcZc8whA"
ftx_api_secret = "76llpF5rCdEaD2D3gJMcbM6R5qfyO8Ccc2XaPb8A"
url_API = 'https://ftx.com/api'

# -------------------- Own functions -----------------------------------

def query_prices(col_name, future_instrument):
  global ftx_api_key
  global ftx_api_secret
    
  client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
    
  # Init pricing dict dict
  time_now = datetime.datetime.now()
  time_now_str = time_now.strftime("%d-%m-%YT%H:%M:%S.%f")
  dict_price_latest = {'time': time_now_str}
  
  # Retrieve prices
  for i in range(len(col_name)):
    asset = col_name[i]#['name']
    coin = asset + '-' + future_instrument
    print('Coin name: ', coin)
    try:
      price = client.get_market(coin)
      # Extracting specific keys from dictionary
      price_temp = dict((k, price[k]) for k in ['last'] if k in price)
      price_temp[asset] = price_temp.pop('last') # Change key to asset name
      print('Price update :', price_temp[asset])
      dict_price_latest.update(price_temp) # Add to pricing dict
    except:
      pass
  return dict_price_latest

# -------------------- Overview Table -----------------------------------
@anvil.server.callable
def read_overview_table():
  return app_tables.overview_table.search()

@anvil.server.callable
def update_overview_table(coin1, coin2, coin3, subaccount):
  global ftx_api_key
  global ftx_api_secret
  if subaccount == 'Main_Account':
    subname = None
  else:
    subname = subaccount
  client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret, subaccount_name=subname)
  
  # delete all existing entries in table
  rows = app_tables.overview_table.search()
  for row in rows:
    row.delete()
    
  coin_list=[coin1,coin2,coin3]
  for coin in coin_list:
    # Add coin1 values
    price_coin = client.get_future(coin)['last']
    ask_coin = client.get_future(coin)['ask']
    bid_coin = client.get_future(coin)['bid']
    
    spread_coin = round((ask_coin - bid_coin),4)
    df_fund = pd.DataFrame(client.get_funding_rates())
    filt_fund = (df_fund['future'] == coin) # filter out current asset
    df_fund = df_fund.loc[filt_fund]
    # Set funding rate to 0.0 in case no PERP contract
    if 'PERP' in coin:
      funding_rate = round((df_fund['rate'].iloc[0] * 100),4) # extract funding rate and round
    else:
      funding_rate = 0.0
    df_pos_coin = client.get_position(coin)
    if df_pos_coin == None:
      no_coin = 0.0
    else:
      no_coin = df_pos_coin['netSize']
    total_coin = round((no_coin * price_coin),4)
    app_tables.overview_table.add_row(coin=coin, price_usd=price_coin,best_bid=bid_coin,best_ask=ask_coin,coin_spread=spread_coin,
                                      funding_rate=funding_rate,nb_coins=no_coin,total_value_usd=total_coin)
    #print(price_coin, ask_coin, bid_coin)
    #print(funding_rate, no_coin, total_coin) 
  return

# -------------------- Order Table -----------------------------------
@anvil.server.callable
def read_order_table():
  return app_tables.order_table.search()

@anvil.server.callable
def update_order_table(coin1, coin2, coin3, subaccount):
  global ftx_api_key
  global ftx_api_secret
  if subaccount == 'Main_Account':
    subname = None
  else:
    subname = subaccount
  client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret, subaccount_name=subname)
  
  # delete all existing entries in table
  rows = app_tables.order_table.search()
  for row in rows:
    row.delete()
  
  # Check for redundancies in coin1, 2 and 3
  # Do not repeat open orders if redundant
  coin_list=[coin1,coin2,coin3]
  if coin3 == coin2:
    if coin2 == coin1:
      coin_list=[coin1]
    elif coin3 == coin1:
      coin_list=[coin1,coin2]
  elif coin3 == coin1:
    coin_list=[coin1,coin2]

  for coin in coin_list:
    # Read open orders
    open_orders = client.get_open_orders(coin)
    df_open_orders = pd.DataFrame(open_orders)
    for i in range(len(df_open_orders)): # Add each open order to data table
        app_tables.order_table.add_row(coin=coin, id=df_open_orders.iloc[i]['id'], limit_price_usd=df_open_orders.iloc[i]['price'],side=df_open_orders.iloc[i]['side'], 
                                       remaining_size=df_open_orders.iloc[i]['remainingSize'], type=df_open_orders.iloc[i]['type'])
  return


# Update Price Chart
@anvil.server.callable
def update_price_chart_old(selected_values):
    global ftx_api_key
    global ftx_api_secret

    asset = selected_values[0] # list of assets
    instrument = selected_values[1] # list of unstruments
    
    client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
    interval = 3600 # '1h'
    limit = 1000 # max. 1000 values
    time_start = datetime.date(2021,6,1)
    unix_start = time.mktime(time_start.timetuple())
    time_end = datetime.datetime.now()
    unix_end = time.mktime(time_end.timetuple())
    
    coin1 = asset[0] + '-' + instrument[0]
    coin2 = asset[0] + '-' + instrument[1]
    coin3 = asset[0] + '-' + instrument[2]
        
    try:
        hist_coin1 = client.get_historical_data(coin1,interval,limit,unix_start,unix_end)
    except:
        hist_coin1 = []
    df_hist_coin1 = pd.DataFrame(hist_coin1)

    try:
        hist_coin2 = client.get_historical_data(coin2,interval,limit,unix_start,unix_end)
    except:
        hist_coin2 = []
    df_hist_coin2 = pd.DataFrame(hist_coin2)

    try:
        hist_coin3 = client.get_historical_data(coin2,interval,limit,unix_start,unix_end)
    except:
        hist_coin3 = []
    df_hist_coin3 = pd.DataFrame(hist_coin3)
    
    # Only provide data in plotly format; layout handled on client-side
    data = []
    trace = go.Scatter(
            x = df_hist_coin1['startTime'],
            y = df_hist_coin1['close'],
            mode = 'lines',
            name = coin1)
    data.append(trace)
    trace = go.Scatter(
            x = df_hist_coin2['startTime'],
            y = df_hist_coin2['close'],
            mode = 'lines',
            line = dict(dash='dot'),
            name = coin2)
    data.append(trace)   
    trace = go.Scatter(
            x = df_hist_coin3['startTime'],
            y = df_hist_coin3['close'],
            mode = 'lines',
            line = dict(dash='dot'),
            name = coin3)
    data.append(trace) 
    return data

@anvil.server.callable
def update_price_chart(selected_values):
  # Get the data from our server function, and store it as 'db_funding'
  db_perp = app_tables.price_perp.search()
  db_0625 = app_tables.price_0625.search()
  db_0924 = app_tables.price_0924.search()
  #db_1231 = app_tables.price_1231.search()

  asset = selected_values[0] # list of assets
  instrument = selected_values[1] # list of unstruments
  
  coin = asset[0]
  coin1 = asset[0] + '-' + instrument[0]
  coin2 = asset[0] + '-' + instrument[1]
  coin3 = asset[0] + '-' + instrument[2]
    
  data = []
  trace = go.Scatter(
    x = [x['time'] for x in db_perp],
    y = [x[coin] for x in db_perp],
    mode = 'lines',
    name = coin1)
  data.append(trace)
  trace = go.Scatter(
    x = [x['time'] for x in db_perp],
    y = [x[coin] for x in db_0625],
    mode = 'lines',
    name = coin2)
  data.append(trace)
  trace = go.Scatter(
    x = [x['time'] for x in db_perp],
    y = [x[coin] for x in db_0924],
    mode = 'lines',
    name = coin3)
  data.append(trace)
  return data
  
# ---------------------------------------------------------------------------------
# Update Funding Chart

@anvil.server.callable
def read_funding_table():
  return app_tables.funding.search()

@anvil.server.callable
def update_funding_chart(selected_values):
  # Get the data from our server function, and store it as 'db_funding'
  db_funding = read_funding_table()

  asset = selected_values[0] # list of assets
  coin1 = asset[0]
  coin2 = asset[1]
  coin3 = asset[2]
    
  data = []
  trace = go.Scatter(
    x = [x['time'] for x in db_funding],
    y = [x[coin1] for x in db_funding],
    mode = 'lines',
    name = coin1)
  data.append(trace)
  trace = go.Scatter(
    x = [x['time'] for x in db_funding],
    y = [x[coin2] for x in db_funding],
    mode = 'lines',
    name = coin2)
  data.append(trace)
  trace = go.Scatter(
    x = [x['time'] for x in db_funding],
    y = [x[coin3] for x in db_funding],
    mode = 'lines',
    name = coin3)
  data.append(trace)
  return data


@anvil.server.callable
@anvil.server.background_task
def update_funding_table():
    global ftx_api_key
    global ftx_api_secret
    
    client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
 
    # Read current funding table
    funding_old = app_tables.funding.search()
    
    # extract column names and store as list
    funding_columns = app_tables.funding.list_columns()
    print(funding_columns[0]['name'])
    col_name = []
    for i in range(len(funding_columns)):
      #print(funding_columns[i]['name'])
      col_name_add = funding_columns[i]['name']
      col_name.append(col_name_add)
    #dict_funding_old = [{'time': r['time'], 'BTC': r['BTC'], 'ETH': r['ETH'], 'LINK': r['LINK']} for r in funding_old]
    print(col_name)
    
    #df_funding_old = pd.DataFrame.from_dict(dict_funding_old)
    #print(df_funding_old)
    
    # Retrieve funding rates
    df_fund = pd.DataFrame(client.get_funding_rates())
    #print(df_fund)
    filt = (df_fund['time'] == df_fund['time'].max()) # Pick latest entries
    df_fund_temp = df_fund.loc[filt]
    df_fund_temp['future'] = df_fund_temp['future'].replace({'-PERP': ''}, regex=True) # delete PERP add-on  
    #print('New funding rates:')
    #print(df_fund_temp)
    df_fund_temp = df_fund_temp[df_fund_temp['future'].isin(col_name)] # filter coins which are in data table
    #print('New funding rates - filtered:')
    #print(df_fund_temp)
    df_fund_latest = df_fund_temp.transpose()
    #print('New funding rates - transposed:')
    #print(df_fund_latest)   
    fund_new_header = df_fund_latest.iloc[0] #grab the first row for the header
    df_fund_latest = df_fund_latest[1:] #take the data less the header row
    df_fund_latest.columns = fund_new_header #set the header row as the df header
    df_fund_latest['time']=df_fund_latest.iloc[1][1]
    df_fund_latest = df_fund_latest.iloc[0] #take the data less the header row    dict_fund_latest=df_fund_latest.to_dict() # converting to dict
    dict_fund_latest = df_fund_latest.to_dict()
    print('Latest funding rates - row:')
    print(dict_fund_latest)  
    #app_tables.funding.add_row(**dict_fund_latest) # Add row to funding data table    
    return

# ---------------------------------------------------------------------------------------------------
@anvil.server.callable
@anvil.server.background_task
def update_price_perp_table():
    global ftx_api_key
    global ftx_api_secret
 
    client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
    
    # Automatic list creation based on data table
    #future_instruments = [r['name'] for r in app_tables.instruments.search()]
    #future_instruments.remove('USD') # Remove USD item, to keep only futures
    #future_instruments.remove('1231') # Remove item, as no valid contracts yet
    future_instruments = ['PERP']
    print(future_instruments)
    
    for future_instrument in future_instruments:
      print(future_instrument)
      # Read current price table & extract column names and store as list
      if future_instrument == 'PERP':
        price_old = app_tables.price_perp.search()
        price_columns = app_tables.price_perp.list_columns()
      elif future_instrument == '0625':
        price_old = app_tables.price_0625.search() 
        price_columns = app_tables.price_0625.list_columns()
      elif future_instrument == '0924':
        price_old = app_tables.price_0924.search()  
        price_columns = app_tables.price_0924.list_columns()
      elif future_instrument == '1231':
        price_old = app_tables.price_1231.search()  
        price_columns = app_tables.price_1231.list_columns()
      else:
        print('no valid data table for: ', future_instrument)

    #print(price_columns[0]['name'])
    col_name = []
    for i in range(len(price_columns)):
      col_name_add = price_columns[i]['name']
      col_name.append(col_name_add)
    col_name.remove('time') # Remove time column, as it will be added with new request
    #print('Column names:')
    #print(col_name)
    
    for future_instrument in future_instruments:
      # Query new prices and store in relevant data table
      dict_price_latest = query_prices(col_name, future_instrument)
      if future_instrument == 'PERP':
        app_tables.price_perp.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '0625':
        app_tables.price_0625.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '0924':
        app_tables.price_0924.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '1231':
        app_tables.price_1231.add_row(**dict_price_latest) # Add row to pricing data table
      else:
        print('no valid data table for: ', future_instrument)    
    print(dict_price_latest)
    return


@anvil.server.callable
@anvil.server.background_task
def update_price_future_table():
    global ftx_api_key
    global ftx_api_secret
 
    client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
    
    # Automatic list creation based on data table
    #future_instruments = [r['name'] for r in app_tables.instruments.search()]
    #future_instruments.remove('USD') # Remove USD item, to keep only futures
    #future_instruments.remove('1231') # Remove item, as no valid contracts yet
    future_instruments = ['0924','0625']
    print(future_instruments)
    
    for future_instrument in future_instruments:
      print(future_instrument)
      # Read current price table & extract column names and store as list
      if future_instrument == 'PERP':
        price_old = app_tables.price_perp.search()
        price_columns = app_tables.price_perp.list_columns()
      elif future_instrument == '0625':
        price_old = app_tables.price_0625.search() 
        price_columns = app_tables.price_0625.list_columns()
      elif future_instrument == '0924':
        price_old = app_tables.price_0924.search()  
        price_columns = app_tables.price_0924.list_columns()
      elif future_instrument == '1231':
        price_old = app_tables.price_1231.search()  
        price_columns = app_tables.price_1231.list_columns()
      else:
        print('no valid data table for: ', future_instrument)

    #print(price_columns[0]['name'])
    col_name = []
    for i in range(len(price_columns)):
      col_name_add = price_columns[i]['name']
      col_name.append(col_name_add)
    col_name.remove('time') # Remove time column, as it will be added with new request
    #print('Column names:')
    #print(col_name)
    
    for future_instrument in future_instruments:
      # Query new prices and store in relevant data table
      dict_price_latest = query_prices(col_name, future_instrument)
      if future_instrument == 'PERP':
        app_tables.price_perp.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '0625':
        app_tables.price_0625.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '0924':
        app_tables.price_0924.add_row(**dict_price_latest) # Add row to pricing data table
      elif future_instrument == '1231':
        app_tables.price_1231.add_row(**dict_price_latest) # Add row to pricing data table
      else:
        print('no valid data table for: ', future_instrument)    
    print(dict_price_latest)
    return

  
# ---------------------------------------------------------------------------------------------
# Automatically load data table by csv file
# REPLACE 'my_table_name' by real table name; click option to automatically add missing columns
@anvil.server.callable
def store_data(file):
  with anvil.media.TempFile(file) as file_name:
    if file.content_type == 'text/csv':
      df = pd.read_csv(file_name)
    else:
      df = pd.read_excel(file_name)
    df = df.replace({pd.np.nan: None})
    for d in df.to_dict(orient="records"):
      # d is now a dict of {columnname -> value} for this row
      # We use Python's **kwargs syntax to pass the whole dict as
      # keyword arguments
      
      #Select tables to be loaded
      #app_tables.funding.add_row(**d) 
      #app_tables.price_perp.add_row(**d) 
      #app_tables.price_0924.add_row(**d) 
      app_tables.spread_long.add_row(**d) 
      
      
      
      