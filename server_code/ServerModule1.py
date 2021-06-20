import anvil.users
# Version Control
# v0.1: initial version with basic Trading functionalities
# v0.2: Webbot functionality, Spread Trade
# ---------------------------------------------------------
# Missing:
# Stop-Loss, Take Profit,  
##############################################################


import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
import json
import numpy as np
import pandas as pd
import datetime
import time
import plotly.graph_objects as go
from . import _exchange_import
from . import _ftx

# Initial setup --> to be updated
ftx_api_key = "fvnZ3Rv-hzvTPSZzy1kF34GYuJfvubXHdcZc8whA"
ftx_api_secret = "76llpF5rCdEaD2D3gJMcbM6R5qfyO8Ccc2XaPb8A"
url_API = 'https://ftx.com/api'

# -------------------- Own functions -----------------------------------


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


# -------------------- Execute Trade -----------------------------------

# delete all existing entries in table
@anvil.server.callable
def delete_tradeexecution_table():
  rows = app_tables.trade_execution.search()
  for row in rows:
    row.delete()

@anvil.server.callable
def read_tradeexecution_table():
  return app_tables.trade_execution.search()

@anvil.server.callable
def update_tradeexecution_table(coin1, coin2, coin3, targetposition_selected, batchsize_selected, limitprice_selected, subaccount_selected, tradedirection_selected,
                 best_limit_checked, market_order_checked, reduce_only_checked, take_profit_checked, stop_loss_checked):
  
  if 'Spread' in tradedirection_selected: # Spread split into 1 Long and 1 Short trade
    # Leg 1 - Coin 1
    current_pos1 = _exchange_import.get_current_pos(subaccount_selected, coin1)
    delta_pos = targetposition_selected - current_pos1
    # Check correct Target Size
    if (delta_pos <= 0 and 'Long' in tradedirection_selected) or (delta_pos >= 0 and 'Short' in tradedirection_selected):
      print('Wrong Target Position!')
      return
    tradedirection_leg1 = tradedirection_selected.replace('Spread', 'Asset1')
    print('Spread - Leg1: ',tradedirection_leg1)
    print('Delta: ', delta_pos)
    # Fill execution table with created Long/Short trade
    app_tables.trade_execution.add_row(target_position=targetposition_selected, batch_size=batchsize_selected,limit_price=0,
      coin1 = coin1,coin2 = coin2,coin3 = coin3, subaccount = subaccount_selected,trade_direction = tradedirection_leg1,
      best_limit = best_limit_checked, market_order = market_order_checked, reduce_only = False, take_profit = False, stop_loss = False, )
    # Leg 2 - Coin 2 = opposite to coin 1
    current_pos2 = _exchange_import.get_current_pos(subaccount_selected, coin2)
    targetposition_leg2 = current_pos2 - delta_pos # Trade same nb of coins in opposite direction than coin1
    if 'Long' in tradedirection_selected:
      tradedirection_leg2 = 'Short_Asset2'
    else:
      tradedirection_leg2 = 'Long_Asset2'
    print('Spread - Leg2: ',tradedirection_leg2)
    print('Target Position - Leg2: ',targetposition_leg2)
    # Fill execution table with created Short/Long trade; opposite to trade 1
    app_tables.trade_execution.add_row(target_position=targetposition_leg2, batch_size=batchsize_selected,limit_price=0,
      coin1 = coin1,coin2 = coin2,coin3 = coin3, subaccount = subaccount_selected,trade_direction = tradedirection_leg2,
      best_limit = best_limit_checked, market_order = market_order_checked, reduce_only = False, take_profit = False, stop_loss = False, )

  else:
    app_tables.trade_execution.add_row(target_position=targetposition_selected, batch_size=batchsize_selected,limit_price=limitprice_selected,
      coin1 = coin1,coin2 = coin2,coin3 = coin3, subaccount = subaccount_selected,trade_direction = tradedirection_selected,
      best_limit = best_limit_checked, market_order = market_order_checked, reduce_only = reduce_only_checked, take_profit = take_profit_checked, stop_loss = stop_loss_checked, )
 
@anvil.server.callable
def execute_trade(subaccount):
  #subaccount = 'Trading'    
  if subaccount == 'Main_Account':
    subname = None
  else:
    subname = subaccount
  client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret, subaccount_name=subname)
  
  for row in app_tables.trade_execution.search(): # Repeat for every trade in trade execution table

    # Read values for current coin
    coin1 = row['coin1']
    coin2 = row['coin2']
    coin3 = row['coin3']
    trade_direction = row['trade_direction']
    target_pos_f = float(row['target_position'])
    if row['batch_size']:
      batch_size_f = float(row['batch_size'])
    else:
      batch_size_f = 0.0
    limit_price = row['limit_price']
    if limit_price:
      limit_price_f = float(limit_price)
    else:
      limit_price_f = 0.0
    market_order = row['market_order']
    reduce_only = row['reduce_only']
    best_limit = row['best_limit']
    stop_loss = row['stop_loss']
    take_profit = row['take_profit']
    
    # Check which is relevant coin base on trade_direction selection
    if '3' in trade_direction:
      coin = coin3
    elif '2' in trade_direction:
      coin = coin2
    else:
      coin = coin1
    print('Current Coin: ', coin)
    
    # Check current position
    current_pos_f = _exchange_import.get_current_pos(subname, coin)
    print('Current Position: ', current_pos_f)
    print('Subaccount: ', subname)
    
    # Get open orders for coin
    open_orders = app_tables.order_table.search(coin=coin)
    # For each row, pull out only the data we want to put into pandas
    dict_open_orders = [{'coin': r['coin'], 'price': r['limit_price_usd'], 'size': r['remaining_size'], 'side': r['side']} for r in open_orders]
    df_open_orders = pd.DataFrame.from_dict(dict_open_orders)
    if open_orders:
      size_highest_bid = _exchange_import.highest_bid_order(df_open_orders)
      size_lowest_ask = _exchange_import.lowest_ask_order(df_open_orders)
    else:
      df_open_orders = []
      size_highest_bid = 0.0
      size_lowest_ask = 0.0
    
    print(df_open_orders)
    
    #open_orders_buy = app_tables.order_table.search(coin=coin,side='buy') # Example of combined search query
    #max_value = app_tables.order_table.search(tables.order_by("limit_price_usd", ascending=False))[0]['limit_price_usd']
    #min_value = app_tables.order_table.search(tables.order_by("limit_price_usd", ascending=True))[0]['limit_price_usd']
   
    # -------- Long trade --------
    if ('Long' in trade_direction) and not stop_loss:
      print('Long direction selected...')
      print('Size highest bid:', size_highest_bid)
      print('Batch size:', batch_size_f)
      try: # Filter only, if there is an existing order
        df_open_orders_long = df_open_orders.loc[df_open_orders['side'] == 'buy']
      except:
        df_open_orders_long = []
      if (len(df_open_orders_long)>0) and (size_highest_bid <= batch_size_f): # Check, if there is an existing dns order, other orders excluded by size
        if best_limit: # adapt open order to best price if best limit checked
          _exchange_import.adjust_order_price('long',coin,subname)
          print('adjust order price: No Trade')
        else:
          print('No Action')
      else:
        limit_price_f = _exchange_import.order_price('long',coin,limit_price,best_limit,subname) # calc order price
        if (target_pos_f > current_pos_f) and (batch_size_f > 0.0): # check correct trading input
          if reduce_only: # only long if in short position (not checked = np.NaN --> float)
            if (target_pos_f <= 0) and (current_pos_f <= 0):
              print('execute long')
              order_response = _exchange_import.execute_order('long', coin, market_order, current_pos_f, target_pos_f, batch_size_f, limit_price_f,subname)
            else:
              print('reduce only: No new Trade')
          else:
            order_response = _exchange_import.execute_order('long', coin, market_order, current_pos_f, target_pos_f, batch_size_f, limit_price_f,subname)
            print('execute long')
        else:
          print('No action: Current Position >= Target Position')
          trade_coins = 0.0
    
    # -------- Stop Loss --------
    elif stop_loss: 
      order_response = _exchange_import.execute_conditional_order('short', coin, True, current_pos_f, target_pos_f, batch_size_f, limit_price_f,subname,'stop') # Only sell as market order
      print('Execute Stop Loss')
    
    
    # -------- Short trade --------
    if ('Short' in trade_direction) and not stop_loss:
      print('Short direction selected...')
      print('Size lowest ask:', size_lowest_ask)
      print('Batch size:', batch_size_f)
      try: # Filter only, if there is an existing order
        df_open_orders_short = df_open_orders.loc[df_open_orders['side'] == 'sell']
      except:
        df_open_orders_short = []
      if (len(df_open_orders_short)>0) and (size_lowest_ask <= batch_size_f): # Check, if there is an existing dns order, other orders excluded by size
        if best_limit: # adapt open order to best price if best limit checked
          order_response = _exchange_import.adjust_order_price('short',coin,subname)
          print('adjust order price: No Trade')
        else:
          print('No Action')
      else:
        limit_price_f = _exchange_import.order_price('short',coin,limit_price,best_limit,subname) # calc order price
        if (target_pos_f < current_pos_f) and (batch_size_f > 0.0): # check correct trading input
          if reduce_only: # only long if in short position (not checked = np.NaN --> float)
            if (target_pos_f >= 0) and (current_pos_f >= 0):
              print('execute short')
              order_response = _exchange_import.execute_order('short', coin, market_order, current_pos_f, target_pos_f, batch_size_f, limit_price_f,subname)
            else:
              print('reduce only: No new Trade')
          else:
            order_response = _exchange_import.execute_order('short', coin, market_order, current_pos_f, target_pos_f, batch_size_f, limit_price_f,subname)
            print('execute short')
        else:
          print('No action: Current Position <= Target Position')
          trade_coins = 0.0
    
  return
 


  
# Update Price Chart
@anvil.server.callable
def update_price_chart(coin1, coin2):
    global ftx_api_key
    global ftx_api_secret

    client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret)
    interval = 3600 # '1h'
    limit = 1000 # max. 1000 values
    time_start = datetime.date(2021,6,1)
    unix_start = time.mktime(time_start.timetuple())
    time_end = datetime.datetime.now()
    unix_end = time.mktime(time_end.timetuple())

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
    return data
  

# -------------------- WebBot -----------------------------------  

@anvil.server.http_endpoint('/webhook',methods=['POST'])
def internet_stream(**response):
  bb = anvil.server.request.body.get_bytes()
  data = json.loads(bb)
  if data['passphrase'] != "q1w2e3r4":
        return {
            "code": "error",
            "message": "Nice try, invalid passphrase"
        }
  
  order_response = ''
  direction = data['direction'].lower()
  action = data['action'].lower()
  coin = data['ticker'].upper() # Get coin from TV ticker
  coin = coin.replace('USDT', '') # Remove USDT from TV ticker
  coin = coin.replace('USD', '') # Remove USD from TV ticker
  coin_perp = coin + '-PERP' # Select asset
  print('Asset: ',coin_perp)
  market_order = data['market_order'] # True or False 
  subaccount = 'Bot'

  client = _ftx.FtxClient(api_key=ftx_api_key, api_secret=ftx_api_secret, subaccount_name=subaccount)
  
  # Execute Bot Long Order
  if action == 'start_deal':
    print('execute order')
    price_perp = client.get_future(coin_perp)['last']
    ask_perp = client.get_future(coin_perp)['ask']
    bid_perp = client.get_future(coin_perp)['bid']
    collateral = _exchange_import.get_collateral(subaccount)
    invest_ratio = 0.05 # Invest 10% of free collateral per trade
    current_pos = _exchange_import.get_current_pos(subaccount, coin_perp) # Current no of coins
    order_size = collateral * invest_ratio / price_perp # No of coins to be ordered
    if direction == 'long':
      target_pos = current_pos + order_size # Target position
      delta_pos = target_pos - current_pos
    else:
      target_pos = current_pos - order_size # Target position
      delta_pos = current_pos - target_pos
    batch_ratio = 5 # No of batches the new order shall be split into
    size_increment = client.get_market(coin_perp)['sizeIncrement']
    batch_size = max((order_size / batch_ratio), size_increment)
    limit_price = 0.0

    if market_order: # Check, if market order
      batch_size = 1.0
      order_response = _exchange_import.execute_order(direction, coin_perp, market_order, current_pos, target_pos, batch_size, limit_price, subaccount) # Perform order
    else:
      while ((delta_pos > 0) and (batch_size > 0.0)):
        if direction == 'long':
          batch_size_exec = min((target_pos-current_pos),batch_size)
        else:
          batch_size_exec = min((current_pos-target_pos),batch_size)
        print(f'Current Position: {current_pos:.4f}')
        print(f'Target Position: {target_pos:.4f}')
        print(f'Batch Size: {batch_size_exec:.4f}')
        try: # Filter only, if there is an existing order
          print('Open orders: ')
          df_open_orders_all = _exchange_import.get_open_order(coin_perp, subaccount)
          if direction == 'long':
            df_open_orders = df_open_orders_all.loc[df_open_orders_all['side'] == 'buy']
          else:
            df_open_orders = df_open_orders_all.loc[df_open_orders_all['side'] == 'sell']
          print(df_open_orders['price'], df_open_orders['size'])
        except:
          df_open_orders = []
          print('No open orders')
        print('Nb of open orders: ',len(df_open_orders))
        if len(df_open_orders)>0: # Check, if there is an existing order
          order_response = _exchange_import.adjust_order_price(direction, coin_perp, subaccount) # Adjust order to best bid price (front running)
          print('adjust order price: No Trade')
          time.sleep(8) # Wait X seconds
        else:
          limit_price = _exchange_import.best_order_price(direction,coin_perp,subaccount) # calc order price
          order_response = _exchange_import.execute_order(direction, coin_perp, market_order, current_pos, target_pos, batch_size_exec, limit_price, subaccount) # Perform order
          print('execute order')
        current_pos = _exchange_import.get_current_pos(subaccount, coin_perp) # Current no of coins
        if direction == 'long':
          delta_pos = target_pos - current_pos
        else:
          delta_pos = current_pos - target_pos
    
  
  # Execute Bot Close Order
  if action == 'close_order':
    print('close order')
    price_perp = client.get_future(coin_perp)['last']
    ask_perp = client.get_future(coin_perp)['ask']
    bid_perp = client.get_future(coin_perp)['bid']
    target_pos = 0.0 # Target position
    current_pos = _exchange_import.get_current_pos(subaccount, coin_perp) # Current no of coins
    if current_pos >=0: # long position
      delta_pos = current_pos - target_pos
      order_direction = 'short'
    else:
      delta_pos = target_pos - current_pos
      order_direction = 'long'
    order_size = abs(current_pos - target_pos) # No of coins to be sold
    batch_ratio = 5 # No of batches the new order shall be split into
    size_increment = client.get_market(coin_perp)['sizeIncrement']
    batch_size = max((order_size / batch_ratio), size_increment)
    limit_price = 0.0

    if market_order: # Check, if market order
      batch_size = 1.0
      order_response = _exchange_import.execute_order(order_direction, coin_perp, market_order, current_pos, target_pos, batch_size, limit_price, subaccount) # Perform order
    else:
      while ((delta_pos > 0) and (batch_size > 0.0)):
        batch_size_exec = min(delta_pos,batch_size)
        try: # Filter only, if there is an existing order
          print('Open orders: ')
          df_open_orders_all = _exchange_import.get_open_order(coin_perp, subaccount)
          if order_direction == 'long':
            df_open_orders = df_open_orders_all.loc[df_open_orders_all['side'] == 'buy']
          else:
            df_open_orders = df_open_orders_all.loc[df_open_orders_all['side'] == 'sell']
          print(df_open_orders['price'], df_open_orders['size'])
        except:
          df_open_orders = []
          print('No open orders')
        print('Nb of open orders: ',len(df_open_orders))
        if len(df_open_orders)>0: # Check, if there is an existing order
          order_response = _exchange_import.adjust_order_price(order_direction,coin_perp,subaccount) # Adjust order to best bid price (front running)
          print('adjust order price: No Trade')
          time.sleep(8) # Wait X seconds
        else:
          limit_price = _exchange_import.best_order_price(order_direction,coin_perp,subaccount) # calc order price
          order_response = _exchange_import.execute_order(order_direction, coin_perp, market_order, current_pos, target_pos, batch_size_exec, limit_price, subaccount) # Perform order
          print('execute short perp')
        current_pos = _exchange_import.get_current_pos(subaccount, coin_perp) # Current no of coins
        if order_direction == 'short':
          delta_pos = current_pos - target_pos
        else:
          delta_pos = target_pos - current_pos
  
  if order_response:
    return {
      "code": "success",
      "message": "order executed"}
  else:
    print("order failed")
    return {
      "code": "error",
      "message": "order failed"}
  
  #return(collateral)

    