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
selected_values = []

# chart titles
charttitle_spread = 'Spread ((Instr.1 - Instr.2) / Instr.1 * 100)'
charttitle_imbalance = 'Imbalance (0 - spread) / (24 * funding)'
charttitle_funding = 'Funding (%) - [Longs pay Shorts if pos.]'

class Homepage(HomepageTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)

    # Any code you write here will run when the form opens.
    global selected_values
    self.asset1_drop_down.items = asset_list
    self.asset2_drop_down.items = asset_list
    self.asset3_drop_down.items = asset_list
    self.instrument1_drop_down.items = instrument_list
    self.instrument2_drop_down.items = instrument_list
    self.instrument3_drop_down.items = instrument_list
    
    selected_values = self.init_coin() # list of 2 lists (asset & instruments)
    print(selected_values)
    # Update Price Graph
    plot_data = anvil.server.call('update_price_chart',selected_values)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
    # Update Funding Graph
    plot_data = anvil.server.call('update_funding_chart',selected_values)
    self.funding_plot.data = plot_data #get data from server
    self.funding_plot.layout = {'title': charttitle_funding,'xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout
    # Update Imbalance Graph
    #plot_data = anvil.server.call('update_imbalance_chart',selected_values)
    #self.imbalance_plot.data = plot_data #get data from server
    #self.imbalance_plot.layout = {'title': charttitle_imbalance,'xaxis': {'title': 'date'}} # specify layout
    #Update Funding Overview Table
    self.repeating_panel_overview_table.items = anvil.server.call('read_overview_table')
    
  # -------------- Own functions ----------------------------------  
  
  def init_coin(self):
    # Initialize asset & instruments
    asset1 = 'BTC'
    asset2 = 'ETH'
    asset3 = 'LINK'
    instrument1 = 'PERP'
    instrument2 = '0924'
    instrument3 = '0625'
    return [asset1, asset2, asset3], [instrument1, instrument2, instrument3] 
      

    
  # -------------- Event functions ----------------------------------    
  
  def asset1_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    global selected_values
    print('Asset1 changed!')
    selected_values[0][0] = self.asset1_drop_down.selected_value # Change Asset 1 in list [asset,instrument]
    print(selected_values)
    # Update Price Graph
    plot_data = anvil.server.call('update_price_chart',selected_values)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
    # Update Funding Graph
    plot_data = anvil.server.call('update_funding_chart',selected_values)
    self.funding_plot.data = plot_data #get data from server
    self.funding_plot.layout = {'title': charttitle_funding,'xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout
    # Update Imbalance Graph
    #plot_data = anvil.server.call('update_imbalance_chart',selected_values)
    #self.imbalance_plot.data = plot_data #get data from server
    #self.imbalance_plot.layout = {'title': charttitle_imbalance,'xaxis': {'title': 'date'}} # specify layout
    
  def instrument1_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument1 changed!')
    selected_values[1][0] = self.instrument1_drop_down.selected_value # Change Instrument 1 in list [asset,instrument]
    print(selected_values)
    # Update Price Graph
    plot_data = anvil.server.call('update_price_chart',selected_values)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout

  def asset2_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Asset2 changed!')
    selected_values[0][1] = self.asset2_drop_down.selected_value # Change Asset 2 in list [asset,instrument]
    # Update Funding Graph
    plot_data = anvil.server.call('update_funding_chart',selected_values)
    self.funding_plot.data = plot_data #get data from server
    self.funding_plot.layout = {'title': charttitle_funding,'xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout
    # Update Imbalance Graph
    #plot_data = anvil.server.call('update_imbalance_chart',selected_values)
    #self.imbalance_plot.data = plot_data #get data from server
    #self.imbalance_plot.layout = {'title': charttitle_imbalance,'xaxis': {'title': 'date'}} # specify layout
    
  def instrument2_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument2 changed!')
    selected_values[1][1] = self.instrument2_drop_down.selected_value # Change Instrument 2 in list [asset,instrument]
    print(selected_values)
    # Update Price Graph
    plot_data = anvil.server.call('update_price_chart',selected_values)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout

  def asset3_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Asset3 changed!')
    selected_values[0][2] = self.asset3_drop_down.selected_value # Change Asset 3 in list [asset,instrument]
    # Update Funding Graph
    plot_data = anvil.server.call('update_funding_chart',selected_values)
    self.funding_plot.data = plot_data #get data from server
    self.funding_plot.layout = {'title': charttitle_funding,'xaxis': {'title': 'date'}} # specify layout
    # Update Spread Graph
    plot_data = anvil.server.call('update_spread_chart',selected_values)
    self.spread_plot.data = plot_data #get data from server
    self.spread_plot.layout = {'title': charttitle_spread,'xaxis': {'title': 'date'}} # specify layout
    # Update Imbalance Graph
    #plot_data = anvil.server.call('update_imbalance_chart',selected_values)
    #self.imbalance_plot.data = plot_data #get data from server
    #self.imbalance_plot.layout = {'title': charttitle_imbalance,'xaxis': {'title': 'date'}} # specify layout
    
  def instrument3_drop_down_change(self, **event_args):
    """This method is called when an item is selected"""
    print('Instrument3 changed!')
    selected_values[1][2] = self.instrument3_drop_down.selected_value # Change Instrument 3 in list [asset,instrument]
    print(selected_values)
    # Update Price Graph
    plot_data = anvil.server.call('update_price_chart',selected_values)
    self.price_plot.data = plot_data #get data from server
    self.price_plot.layout = {'title': 'Price (USD)','xaxis': {'title': 'date'}} # specify layout

  def funding_loader_change(self, file, **event_args):
    """This method is called when a new file is loaded into this FileLoader"""
    anvil.server.call('store_data',file)
    alert('check the Data Tables in the IDE', title='records have been added to your data table')

  def update_funding_button_click(self, **event_args):
    """This method is called when the button is clicked"""
    #anvil.server.call('update_funding_table')
    anvil.server.call('update_price_perp_table')
    anvil.server.call('update_price_future_table')
    alert('check the Data Tables in the IDE', title='records have been added to your data table')

  def test_button_click(self, **event_args):
    """This method is called when the button is clicked"""
    anvil.server.call('update_overview_table')
    #Update Funding Overview Table
    self.repeating_panel_overview_table.items = anvil.server.call('read_overview_table')






  










