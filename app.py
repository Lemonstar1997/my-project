#from operator import length_hint

import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="礼盒运费计算器",
    page_icon="📦",
    layout="centered",
    initial_sidebar_state="expanded"
)

#加载数据文件
@st.cache_data
def load_data():
    box_dimensions = pd.read_csv("data/box_dimensions.csv")
    box_weights = pd.read_csv("data/box_weights.csv")
    shipping_rates = pd.read_csv("data/shipping_rates.csv")
    china_regions = pd.read_csv("data/china_regions.csv")
    return box_dimensions, box_weights, shipping_rates, china_regions
box_dimensions, box_weights, shipping_rates, china_regions = load_data

# 计算单盒体积重量（航空标准：体积/6000）
def calculate_volume_weight(length, width, height):
    volume = length * width * height
    return volume/6000

#计算包裹总实际重量
def calculate_actual_weight(box_type, quantity):
    weight_per_box = box_weights.loc[box_weights['礼盒类型'] == box_type, '单盒重量(kg)'.values[0]]
    return weight_per_box * quantity

#计算包裹总计费重量
def calculate_chargeable_weight(box_type, quantity):
    #获取礼盒尺寸
    dimensions = box_dimensions.loc[box_dimensions['礼盒类型'] == box_type,['长(cm)','宽(cm)','高(cm)']].values[0]
    length, width, height = dimensions

    #计算单盒体积
    volume_weight_per_box = calculate_volume_weight(length, width, height)

    #计算总实际重量、总体积重量
    actual_weight = calculate_actual_weight(box_type, quantity)
    total_volume_weight = volume_weight_per_box * quantity
    #取较大值作为计费重量
    chargeable_weight = max(actual_weight, total_volume_weight)

    return chargeable_weight

#计算运费
def calculate_shipping_cost(chargeable_weight, origin, destination, shipping_method):
    #获取运费费率
    rates = shipping_rates.loc[
        (shipping_rates['发货地'] == origin)&
        (shipping_rates['目的地'] == destination)&
        (shipping_rates['快递公司'] == shipping_method)
    ]

    if rates.empty:
        return None

    base_fee = rates['起送费(元)'].value[0]
    rate_20kg = rates['20kg以内续重(元/kg)'].value[0]
    rate_30kg = rates['30kg以内续重(元/kg)'].value[0]

    #计算运费
    if chargeable_weight <= 1:
        total_cost = base_fee
    elif chargeable_weight <= 20:
        total_coat = base_fee + rate_20kg * (chargeable_weight - 1)
    elif chargeable_weight <= 30:
        total_cost = base_fee + rate_20kg * 19 + rate_30kg * (chargeable_weight - 20)
    else:
        total_cost = base_fee + rate_20kg * 19 + rete_30kg * 10 + rate_30kg * (chargeable_weight - 30)

    return total_cost

#主界面
st.title("礼盒运费计算器")

#快递公司选择
shipping_method = st.selectbox("快递公司",["顺丰标快快递","顺丰大件物流","顺丰特快航空"])

#礼盒选择区域
st.subheader("礼盒信息")

#初始化会话状态
if 'items' not in st.session_state:
    st.session_state.items = []

#添加礼盒按钮
if st.button("➕ 添加礼盒"):
    st.session_state.items.append({
        'box_type': None,
        'quantity': 0
    })

#显示礼盒列表
for i, item in enumerate(st.session_state.items):
    col1, col2, col3 = st.columns([3, 2, 1])

    with col1:
        box_type = st.selectbox(f"礼盒类型{i+1}", box_dimensions['礼盒类型'].unique(), key=f"box_{i}")

    with col2:
        quantity = st.number_input(f"数量{i+1}", min_value=0, step=1, key=f"quantity_{i}")

    with col3:
        if st.button(f"🗑️删除", key=f"delete_{i}"):
            st.session_state.items.pop(i)
            st.experimental_rerun()

    #更新会话状态
    st.session_state.items[i]['box_type'] = box_type
    st.session_state.items[i]['quantity'] = quantity

#发货地和目的地
st.subheader("运输信息")

col1, col2, col3 = st.column(3)

with col1:
    origin = st.text_input("发货地", value="杭州")

with col2:
    province = st.selectbox("目的地省份", china_regions['省份'].unique())

with col3:
    cities = china_regions.loc[china_regions['省份'] == province, '城市'].unique()
    city = st.selectbox("目的地城市", cities)

#计算按钮
if st.button("计算运费"):
    #计算总计费重量
    total_chargeable_weight = 0

    for item in st.session_state.items:
        box_type = item['box_type']
        quantity = item['quantity']

        if box_type and quantity > 0:
            chargeable_weight = calculate_chargeable_weight(box_type, quantity)
            total_chargeable_weight += chargeable_weight
    if total_chargeable_weight > 0:
    #计算运费
    total_cost = calculate_shipping_cost(total_chargeable_weight, origin, destination, shipping_method)

    if total_cost is not None:
        st.success(f"预估运费：{total_cost:.2f}元")
        st.info(f"计费重量：{total_chargeable_weight:.2f}kg")
    else:
        st.error("⚠️未找到对应的运费费率")
else:
    st.warning("⚠️请至少选择一款礼盒并填写数量")

#数据管理区域
st.sidebar.header("数据管理")

#显示数据统计
st.sidebar.subheader("礼盒信息统计")
st.sidebar.write(f"礼盒类型数量：{len(box_dimensions)}")