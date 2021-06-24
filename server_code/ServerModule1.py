# Version Control
# v0.1: initial version 
# ---------------------------------------------------------
# Missing:
#   spot-USD values, summary table, simplify future change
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
    if future_instrument == 'USD':
      coin = asset + '/USD'
    else:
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

def read_price_chart(asset, instrument):
  # Get the data from correct data table
  db_perp = app_tables.price_perp.search()
  db_0625 = app_tables.price_0625.search()
  db_0924 = app_tables.price_0924.search()
  #db_1231 = app_tables.price_1231.search()
  db_spot = app_tables.price_spot.search()
 
  # y_graphx = first selected instrument
  if instrument == 'PERP':
    print('Instrument = PERP')
    y_graph = [x[coin] for x in db_perp]
  elif instrument == 'USD':
    print('Instrument = USD')
    y_graph = [x[coin] for x in db_spot]
  elif instrument == '0924':
    print('Instrument = 0924')
    y_graph = [x[coin] for x in db_0924]
  else:
    print('Instrument = 0625 or other')
    y_graph = [x[coin] for x in db_0625]
    
  return y_graph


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
    app_tables.funding.add_row(**dict_fund_latest) # Add row to funding data table    
    return

# ---------------------------------------------------------------------------------------------------
# Pricing Table & Chart

@anvil.server.callable
def update_price_chart(selected_values):
  # Get the data from our server function, and store it as 'db_funding'
  db_perp = app_tables.price_perp.search()
  db_0625 = app_tables.price_0625.search()
  db_0924 = app_tables.price_0924.search()
  #db_1231 = app_tables.price_1231.search()
  db_spot = app_tables.price_spot.search()
  db_funding = read_funding_table()

  asset = selected_values[0] # list of assets
  instrument = selected_values[1] # list of instruments
  
  coin = asset[0]
  coin1 = asset[0] + '-' + instrument[0]
  coin2 = asset[0] + '-' + instrument[1]
  coin3 = asset[0] + '-' + instrument[2]
  print('Selected Instruments: ')
  print(coin1, coin2, coin3)
  
  data = []
  x_axis = [x['time'] for x in db_funding]
  # y_graphx = first selected instrument
  if instrument[0] == 'PERP':
    print('Instrument1 = PERP')
    y_graph1 = [x[coin] for x in db_perp]
    y_graph2 = [x[coin] for x in db_perp]
    y_graph3 = [x[coin] for x in db_perp]
  elif instrument[0] == 'USD':
    print('Instrument1 = USD')
    y_graph1 = [x[coin] for x in db_spot]
    y_graph2 = [x[coin] for x in db_spot]
    y_graph3 = [x[coin] for x in db_spot]
  elif instrument[0] == '0924':
    print('Instrument1 = 0924')
    y_graph1 = [x[coin] for x in db_0924]
    y_graph2 = [x[coin] for x in db_0924]
    y_graph3 = [x[coin] for x in db_0924]
  else:
    print('Instrument1 = 0625 or other')
    y_graph1 = [x[coin1] for x in db_0625]
    y_graph2 = [x[coin2] for x in db_0625]
    y_graph3 = [x[coin3] for x in db_0625]
  
  y_graph2 = read_price_table(coin, instrument[1])
  #y_perp = [x[coin] for x in db_perp]
  
  trace = go.Scatter(
    x = x_axis,
    y = y_graph1,
    mode = 'lines',
    name = coin1)
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = y_graph2,
    mode = 'lines',
    name = coin2)
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = [x[coin] for x in db_0924],
    mode = 'lines',
    name = coin3)
  data.append(trace)
  return data
  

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
    future_instruments = ['USD','PERP']
    print(future_instruments)
    
    for future_instrument in future_instruments:
      print(future_instrument)
      # Read current price table & extract column names and store as list
      if future_instrument == 'PERP':
        price_old = app_tables.price_perp.search()
        price_columns = app_tables.price_perp.list_columns()
      elif future_instrument == 'USD':
        price_old = app_tables.price_spot.search() 
        price_columns = app_tables.price_spot.list_columns()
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
      elif future_instrument == 'USD':
        app_tables.price_spot.add_row(**dict_price_latest) # Add row to pricing data table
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


'''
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
    return'''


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

# ---------------------------------------------------------------------------------------------------
# Spread & Imbalance

@anvil.server.callable
def update_spread_chart(selected_values):
  # Get the data from our server function, and store it as 'db_funding'
  db_perp = app_tables.price_perp.search()
  db_0625 = app_tables.price_0625.search()
  db_0924 = app_tables.price_0924.search()
  #db_1231 = app_tables.price_1231.search()
  db_funding = read_funding_table()

  asset = selected_values[0] # list of assets
  instrument = selected_values[1] # list of instruments
  print('Selected instruments: ',instrument)
  
  coin1 = asset[0]
  coin2 = asset[1]
  coin3 = asset[2]
  data = []
  
  # calculate spread
  x_axis = [x['time'] for x in db_funding]
  # y_perpx = first selected instrument
  if instrument[0] == 'PERP':
    print('Instrument1 = PERP')
    y_perp1 = [x[coin1] for x in db_perp]
    y_perp2 = [x[coin2] for x in db_perp]
    y_perp3 = [x[coin3] for x in db_perp]
  elif instrument[0] == '0924':
    print('Instrument1 = 0924')
    y_perp1 = [x[coin1] for x in db_0924]
    y_perp2 = [x[coin2] for x in db_0924]
    y_perp3 = [x[coin3] for x in db_0924]
  else:
    print('Instrument1 = 0625 or other')
    y_perp1 = [x[coin1] for x in db_0625]
    y_perp2 = [x[coin2] for x in db_0625]
    y_perp3 = [x[coin3] for x in db_0625]

  # y_perpx = first selected instrument
  if instrument[1] == 'PERP':
    print('Instrument2 = PERP')
    y_future1 = [x[coin1] for x in db_perp]
    y_future2 = [x[coin2] for x in db_perp]
    y_future3 = [x[coin3] for x in db_perp]
  elif instrument[1] == '0924':
    print('Instrument2 = 0924')
    y_future1 = [x[coin1] for x in db_0924]
    y_future2 = [x[coin2] for x in db_0924]
    y_future3 = [x[coin3] for x in db_0924]
  else:
    print('Instrument2 = 0625 or other')
    y_future1 = [x[coin1] for x in db_0625]
    y_future2 = [x[coin2] for x in db_0625]
    y_future3 = [x[coin3] for x in db_0625]    
    
  #y_perp1 = [x[coin1] for x in db_perp]
  #y_perp2 = [x[coin2] for x in db_perp]
  #y_perp3 = [x[coin3] for x in db_perp]
  
  #y_future1 = [x[coin1] for x in db_0924]
  #y_future2 = [x[coin2] for x in db_0924]
  #y_future3 = [x[coin3] for x in db_0924]
  
  y_spread1 = []
  y_spread2 = []
  y_spread3 = []
  print('Length perp1: ', len(y_perp1))
  print('Length perp2: ', len(y_perp2))
  print('Length perp3: ', len(y_perp3))
  print('Length Fut1: ', len(y_future1))
  print('Length Fut2: ', len(y_future2))
  print('Length Fut3: ', len(y_future3))
  for i in range(len(y_perp1)):
    #print('Loop: ',i)
    #print('Perp, 0625, 0924')
    #print(y_perp[i],y_future1[i],y_future2[i])
    y_spread1.append(100 * (y_perp1[i] - y_future1[i]) / y_perp1[i])
    y_spread2.append(100 * (y_perp2[i] - y_future2[i]) / y_perp2[i])
    y_spread3.append(100 * (y_perp3[i] - y_future3[i]) / y_perp3[i])
  
  trace = go.Scatter(
    x = x_axis,
    y = y_spread1,
    mode = 'lines',
    name = coin1 + ': ' + instrument[0] + ' - ' + instrument[1]) 
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = y_spread2,
    mode = 'lines',
    name = coin2 + ': ' + instrument[0] + ' - ' + instrument[1]) 
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = y_spread3,
    mode = 'lines',
    name = coin3 + ': ' + instrument[0] + ' - ' + instrument[1]) 
  data.append(trace)
  return data
  

@anvil.server.callable
def update_imbalance_chart(selected_values):
  # Get the data from our server function, and store it as 'db_funding'
  db_perp = app_tables.price_perp.search()
  db_0625 = app_tables.price_0625.search()
  db_0924 = app_tables.price_0924.search()
  #db_1231 = app_tables.price_1231.search()

  db_funding = read_funding_table()
  instrument = selected_values[1] # list of unstruments
  asset = selected_values[0] # list of assets

  # Funding
  coin1 = asset[0]
  coin2 = asset[1]
  coin3 = asset[2]
   
  #coin = asset[0]
  #coin1 = asset[0] + '-' + instrument[0]
  #coin2 = asset[0] + '-' + instrument[1]
  #coin3 = asset[0] + '-' + instrument[2]
    
  data = []
  # calculate spread
  x_axis = [x['time'] for x in db_funding]
  y_fund1 = [x[coin1] for x in db_funding]
  y_fund2 = [x[coin2] for x in db_funding]
  y_fund3 = [x[coin3] for x in db_funding]
  y_perp = [x[coin1] for x in db_perp]
  y_future = [x[coin1] for x in db_0924]
  
  y_spread = []
  y_imbalance1 = []
  y_imbalance2 = []
  y_imbalance3 = []
  print('Length Fund: ', len(y_fund1))
  print('Length Fut: ', len(y_future))
  for i in range(len(y_future)):
    #print('Loop: ',i)
    #print('Perp, 0625, 0924')
    #print(y_perp[i],y_future1[i],y_future2[i])
    try:
      y_spread.append(100 * (y_perp[i] - y_future[i]) / y_perp[i])
    except:
      y_spread.append(0)
    try:
      y_imbalance1.append(( 0 - y_spread[i]) / (24 * y_fund1[i]))
    except:
      y_imbalance1.append(0)
    try:
      y_imbalance2.append(( 0 - y_spread[i]) / (24 * y_fund2[i]))
    except:
      y_imbalance2.append(0)
    try:
      y_imbalance3.append(( 0 - y_spread[i]) / (24 * y_fund3[i]))
    except:
      y_imbalance3.append(0)
  #print('Y_Imbalance1: ', y_imbalance1)
  #print('Y_Imbalance2: ', y_imbalance2)
  #print('Y_Imbalance3: ', y_imbalance3)
  
  trace = go.Scatter(
    x = x_axis,
    y = y_imbalance1,
    mode = 'lines',
    name = coin1 + ': Imbalance')
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = y_imbalance2,
    mode = 'lines',
    name = coin2 + ': Imbalance')
  data.append(trace)
  trace = go.Scatter(
    x = x_axis,
    y = y_imbalance3,
    mode = 'lines',
    name = coin3 + ': Imbalance')
  data.append(trace)
  return data
  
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
      app_tables.price_spot.add_row(**d) 
      #app_tables.spread_long.add_row(**d) 
      
      
      
      