import os
import re
from typing import Optional

import streamlit as st
import pandas as pd
import numpy as np


import plotly.express as px




@st.cache_data
def load_and_clean(csv_path: str) -> pd.DataFrame:
	"""Load CSV and clean prices and locations.

	Produces columns:
	- price_ngn: numeric price in Naira (float)
	- state: simplified location/state string
	"""
	if not os.path.exists(csv_path):
		raise FileNotFoundError(f"CSV not found at {csv_path}")

	df = pd.read_csv(csv_path)

	
	df.columns = [c.strip() for c in df.columns]

	def parse_price(val: Optional[str]) -> Optional[float]:
		if pd.isna(val):
			return np.nan
		s = str(val)
		m = re.search(r"([0-9]{1}[0-9,\.]+)", s.replace('\xa0', '').replace(' ', ''))
		if not m:
			return np.nan
		num = m.group(1)
		num = num.replace(',', '')
		try:
			return float(num)
		except Exception:
			return np.nan

	def extract_state(loc: Optional[str]) -> Optional[str]:
		if pd.isna(loc):
			return None
		s = str(loc)
		parts = re.split(r'[,/\\|;\-]', s)
		for p in parts:
			p = p.strip()
			if p:
				return p
		return None

	df['price_ngn'] = df.get('Prices').apply(parse_price) if 'Prices' in df.columns else np.nan
	df['state'] = df.get('Locations').apply(extract_state) if 'Locations' in df.columns else None

	return df


def main():
	st.set_page_config(page_title='Marketplace Analytics', layout='wide')
	st.title('Marketplace Analytics')

	csv_path = os.path.join(os.path.dirname(__file__), 'Datas.csv')

	try:
		df = load_and_clean(csv_path)
	except FileNotFoundError:
		st.error("Datas.csv not found in the project root. Place the file next to app.py and reload.")
		return

	st.sidebar.header('Filters')
	cat_options = ['All'] + sorted(df['Categories'].dropna().unique().tolist()) if 'Categories' in df.columns else ['All']
	chosen_cat = st.sidebar.selectbox('Category', cat_options)

	subcat_options = ['All']
	if 'Subcategories' in df.columns:
		if chosen_cat != 'All' and 'Categories' in df.columns:
			subcat_options += sorted(df.loc[df['Categories'] == chosen_cat, 'Subcategories'].dropna().unique().tolist())
		else:
			subcat_options += sorted(df['Subcategories'].dropna().unique().tolist())
	chosen_subcat = st.sidebar.selectbox('Subcategory', subcat_options)

	state_options = ['All'] + sorted(df['state'].dropna().unique().tolist())
	chosen_state = st.sidebar.selectbox('State', state_options)

	brand_options = ['All'] + sorted(df['Brands'].dropna().unique().tolist()) if 'Brands' in df.columns else ['All']
	chosen_brand = st.sidebar.selectbox('Brand', brand_options)

	# Price range slider
	min_price = float(np.nanmin(df['price_ngn'])) if 'price_ngn' in df.columns else 0.0
	max_price = float(np.nanmax(df['price_ngn'])) if 'price_ngn' in df.columns else 1.0
	price_range = st.sidebar.slider('Price range (NGN)', min_value=0.0, max_value=max(1.0, max_price), value=(min_price, max_price))

	# Apply filters
	view = df.copy()
	if chosen_cat != 'All' and 'Categories' in view.columns:
		view = view[view['Categories'] == chosen_cat]
	if chosen_subcat != 'All' and 'Subcategories' in view.columns:
		view = view[view['Subcategories'] == chosen_subcat]
	if chosen_state != 'All':
		view = view[view['state'] == chosen_state]
	if chosen_brand != 'All' and 'Brands' in view.columns:
		view = view[view['Brands'] == chosen_brand]
	if 'price_ngn' in view.columns:
		view = view[(view['price_ngn'] >= price_range[0]) & (view['price_ngn'] <= price_range[1])]

	
	c1, c2, c3, c4 = st.columns(4)
	total_listings = len(view)
	avg_price = view['price_ngn'].mean() if 'price_ngn' in view.columns else np.nan
	median_price = view['price_ngn'].median() if 'price_ngn' in view.columns else np.nan
	unique_brands = view['Brands'].nunique() if 'Brands' in view.columns else 0

	c1.metric('Listings', f"{total_listings}")
	c2.metric('Average price (NGN)', f"{avg_price:,.0f}" if not np.isnan(avg_price) else 'N/A')
	c3.metric('Median price (NGN)', f"{median_price:,.0f}" if not np.isnan(median_price) else 'N/A')
	c4.metric('Unique brands', f"{unique_brands}")

	# Charts
	st.subheader('Category volume')
	if 'Categories' in view.columns:
		cat_counts = view['Categories'].value_counts().reset_index()
		cat_counts.columns = ['category', 'count']
		fig_cat = px.bar(cat_counts, x='category', y='count', title='Listings per Category')
		st.plotly_chart(fig_cat, use_container_width=True)

	st.subheader('Geographic concentration')
	if 'state' in view.columns:
		state_counts = view['state'].value_counts().reset_index()
		state_counts.columns = ['state', 'count']
		fig_state = px.bar(state_counts.head(20), x='state', y='count', title='Top states by listings')
		st.plotly_chart(fig_state, use_container_width=True)

	st.subheader('Price distribution')
	if 'price_ngn' in view.columns:
		fig_hist = px.histogram(view, x='price_ngn', nbins=50, title='Price distribution (NGN)')
		st.plotly_chart(fig_hist, use_container_width=True)

		st.subheader('Price by Category')
		if 'Categories' in view.columns:
			fig_box = px.pie(view, names='Categories', values='price_ngn', title='Price by Category')
			st.plotly_chart(fig_box, use_container_width=True)

	st.subheader('Brand popularity (top 20)')
	if 'Brands' in view.columns:
		brand_counts = view['Brands'].value_counts().reset_index()
		brand_counts.columns = ['brand', 'count']
		fig_brand = px.bar(brand_counts.head(20), x='brand', y='count', title='Top brands by listing count')
		st.plotly_chart(fig_brand, use_container_width=True)

	# Condition distribution if present
	if 'Condition' in view.columns:
		st.subheader('Condition distribution')
		cond = view['Condition'].fillna('Unknown').value_counts(normalize=True).reset_index()
		cond.columns = ['condition', 'pct']
		fig_cond = px.pie(cond, names='condition', values='pct', title='Condition distribution')
		st.plotly_chart(fig_cond, use_container_width=True)

	# Data preview and download
	st.subheader('Data preview')
	st.dataframe(view.head(200))

	csv_bytes = view.to_csv(index=False).encode('utf-8')
	st.download_button('Download filtered CSV', data=csv_bytes, file_name='filtered_datas.csv', mime='text/csv')


if __name__ == '__main__':
	main()


