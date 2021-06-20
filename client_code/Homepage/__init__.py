from ._anvil_designer import HomepageTemplate
from anvil import *
import anvil.users
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import plotly.graph_objects as go
#import plotly.express as px

# Drop-down lists based on datatable entries
asset_list = [(asset['name']) for asset in app_tables.assets.search()]
instrument_list = [(instrument['name']) for instrument in app_tables.instruments.search()]
subaccount_list = [(subaccount['name']) for subaccount in app_tables.subaccounts.search()] 
tradedirection_list = [(tradedirection['name']) for tradedirection in app_tables.trade_directions.search()]



class Homepage(HomepageTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)

    # Any code you write here will run when the form opens.
    anvil.users.login_with_form() # User Login
    anvil.server.call('delete_tradeexecution_table') # empty trade execution table, too avoid unwanted trades
    self.repeating_panel_overview_table.items = anvil.server.call('read_overview_table')
    self.repeating_panel_order_table.items = anvil.server.call('read_order_table')
    
    self.asset1_drop_down.items = asset_list
    self.asset2_drop_down.items = asset_list
    self.asset3_drop_down.items = asset_list
    self.instrument1_drop_down.items = instrument_list
    self.instrument2_drop_down.items = instrument_list
    self.instrument3_drop_down.items = instrument_list
    self.subaccount_drop_down.items = subaccount_list
    self.tradedirection_drop_down.items = tradedirection_list
    
    plot_data = anvil.server.call('update_price_chart','BTC-PERP', 'BTC-0924')
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
    
  # -------------- Own functions ----------------------------------  
  
  def create_coin(self, coin_number):
    # Build the coin based on separated asset and instrument input 
    # Initialize coin
    asset = 'BTC'
    # Check for the specific selected dropdown menu (coin1, 2 or 3)
    if coin_number == 1:  
      instrument = 'PERP' # NOTE: to be replaced with table read
      # Update values in case new field in drop-down is selected
      if self.asset1_drop_down.selected_value:
        asset = self.asset1_drop_down.selected_value 
      if self.instrument1_drop_down.selected_value:
        instrument = self.instrument1_drop_down.selected_value
    if coin_number == 2:  
      instrument = '0625'# NOTE: to be replaced with table read
      # Update values in case new field in drop-down is selected
      if self.asset2_drop_down.selected_value:
        asset = self.asset2_drop_down.selected_value 
      if self.instrument2_drop_down.selected_value:
        instrument = self.instrument2_drop_down.selected_value
    if coin_number == 3:  
      instrument = '0924' # NOTE: to be replaced with table read
      # Update values in case new field in drop-down is selected
      if self.asset3_drop_down.selected_value:
        asset = self.asset3_drop_down.selected_value 
      if self.instrument3_drop_down.selected_value:
        instrument = self.instrument3_drop_down.selected_value
    coin = asset + '-' + instrument    
    return coin

  def get_subaccount(self):
    # Initial values for drop-down menu
    subaccount_selected = 'Trading' 
    # Update values in case new field in drop-down is selected
    if self.subaccount_drop_down.selected_value:
      subaccount_selected = self.subaccount_drop_down.selected_value
    return subaccount_selected
  
  def get_tradedirection(self):
    # Initial values for drop-down menu
    tradedirection_selected = '' 
    # Update values in case new field in drop-down is selected
    if self.tradedirection_drop_down.selected_value:
      tradedirection_selected = self.tradedirection_drop_down.selected_value
    return tradedirection_selected 
    
      
  # -------------- Event functions ----------------------------------    
  
  def asset1_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Asset1 changed!')

  def instrument1_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument1 changed!')

  def asset2_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Asset2 changed!')

  def instrument2_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument2 changed!')

  def asset3_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Asset3 changed!')

  def instrument3_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument3 changed!')

  def subaccount_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Subaccount changed!')

  def input_target_position_pressed_enter(self, **event_args):
    """This method is called when the user presses Enter in this text box"""
    print('Target Position entered!')

  def drop_down_1_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Trade Direction changed!')
  
  def execution_button_click(self, **event_args):
    """This method is called when the button is clicked"""
    
    # Build coins based on separate asset and instrument inputs
    coin1 = self.create_coin(1)
    coin2 = self.create_coin(2)
    coin3 = self.create_coin(3)
    # Read drop-down menus drop-down menus
    subaccount_selected = self.get_subaccount()
    tradedirection_selected = self.get_tradedirection()
    # Read all other input fields
    targetposition_selected = self.input_target_position.text
    batchsize_selected = self.input_batch_size.text
    limitprice_selected = self.input_limit_price.text
    best_limit_checked = self.best_limit_check_box.checked
    market_order_checked = self.market_order_check_box.checked
    reduce_only_checked = self.reduce_only_check_box.checked
    take_profit_checked = self.take_profit_check_box.checked
    stop_loss_checked = self.stop_loss_check_box.checked
    ok_clicked = alert(title='Are you sure?', large=True)
    if ok_clicked:
        print('Execution Button pressed!')
        anvil.server.call('update_tradeexecution_table', coin1, coin2, coin3, 
                          targetposition_selected, batchsize_selected, limitprice_selected, subaccount_selected, tradedirection_selected,
                         best_limit_checked, market_order_checked, reduce_only_checked, take_profit_checked, stop_loss_checked)


  def timer_1_tick(self, **event_args):
    """This method is called Every [interval] seconds. Does not trigger if [interval] is 0."""  
    # Build coin1 and 2 based on individual asset and instrument input
    coin1 = self.create_coin(1)
    coin2 = self.create_coin(2)
    coin3 = self.create_coin(3)
    subaccount = self.get_subaccount()
    # Execute Trade
    self.repeating_panel_execution_table.items = anvil.server.call('read_tradeexecution_table') # Present updated table
    anvil.server.call('execute_trade', subaccount)
    # Update overview table
    anvil.server.call('update_overview_table',coin1, coin2, coin3, subaccount) # Query new values
    self.repeating_panel_overview_table.items = anvil.server.call('read_overview_table') # Present updated table
    # Update order table
    anvil.server.call('update_order_table',coin1, coin2, coin3, subaccount) # Query new values
    self.repeating_panel_order_table.items = anvil.server.call('read_order_table') # Present updated table
    # Update price graph
    plot_data = anvil.server.call('update_price_chart',coin1, coin2)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
 










