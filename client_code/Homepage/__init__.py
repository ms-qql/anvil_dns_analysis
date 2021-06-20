from ._anvil_designer import HomepageTemplate
from anvil import *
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
   
    self.asset1_drop_down.items = asset_list
    self.asset2_drop_down.items = asset_list
    self.asset3_drop_down.items = asset_list
    self.instrument1_drop_down.items = instrument_list
    self.instrument2_drop_down.items = instrument_list
    self.instrument3_drop_down.items = instrument_list
    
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

  def drop_down_1_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Trade Direction changed!')
  
  
  def timer_1_tick(self, **event_args):
    """This method is called Every [interval] seconds. Does not trigger if [interval] is 0."""  
    # Update price graph
    plot_data = anvil.server.call('update_price_chart',coin1, coin2)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
 










