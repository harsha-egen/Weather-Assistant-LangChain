import os

import requests
import streamlit as st
from dotenv import load_dotenv
from langchain.agents import AgentType, initialize_agent
from langchain.tools import StructuredTool
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

load_dotenv()

# Define structured input schema for the tools
class WeatherModel(BaseModel):
    latitude: float
    longitude: float

class LatitudeLongitudeModel(BaseModel):
    city_name: str


# Tool function to fetch weather details
def get_weather(latitude: float, longitude: float) -> dict:
    API_KEY = os.getenv("WEATHER_API_KEY")
    API_URL = (
        f"https://api.openweathermap.org/data/2.5/weather?lat={latitude}&lon={longitude}&appid={API_KEY}&units=metric"
    )
    response = requests.get(API_URL)
    return response.json()


# Tool function to fetch latitude and longitude
def get_latitude_longitude(city_name: str) -> list:
    API_KEY = os.getenv("WEATHER_API_KEY")
    API_URL = f"http://api.openweathermap.org/geo/1.0/direct?q={city_name}&limit=3&appid={API_KEY}"
    response = requests.get(API_URL)
    return response.json()


# Create structured tools using StructuredTool
weather_tool = StructuredTool.from_function(
    func=get_weather,
    name="get_weather",
    description="Fetch the weather details for given latitude and longitude.",
    args_schema=WeatherModel,
)

latitude_longitude_tool = StructuredTool.from_function(
    func=get_latitude_longitude,
    name="get_latitude_longitude",
    description="Fetch the latitude and longitude for a city name.",
    args_schema=LatitudeLongitudeModel,
)

# Initialize LangChain Agent
# Ensure required API keys are present and provide clear messages in Streamlit
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    st.error(
        "OpenAI API key not found. Set `OPENAI_API_KEY` in your environment or in a .env file."
    )
    st.stop()

if not os.getenv("WEATHER_API_KEY"):
    st.warning(
        "Weather API key (`WEATHER_API_KEY`) not found. Geocoding/weather requests may fail."
    )

# Choose model via environment or fall back to a broadly available model
preferred_model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
llm = None
try:
    llm = ChatOpenAI(model=preferred_model, temperature=0)
except Exception as e:
    st.warning(f"Failed to initialize model '{preferred_model}': {e}")
    if preferred_model != "gpt-3.5-turbo":
        st.info("Falling back to 'gpt-3.5-turbo'.")
        try:
            llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
        except Exception as e2:
            st.error(f"Failed to initialize fallback model: {e2}")
            st.stop()
    else:
        st.error("No usable OpenAI model available. Check your API key and model access.")
        st.stop()

try:
    agent = initialize_agent(
        tools=[latitude_longitude_tool, weather_tool],
        llm=llm,
        agent=AgentType.OPENAI_FUNCTIONS,
        # verbose=True,
    )
except Exception as e:
    st.error(f"Failed to initialize the agent: {e}")
    st.stop()

# Streamlit App UI
st.title("🌤️ Weather Agent using LangChain")

user_query = st.text_input("Enter your query about the weather:")

if st.button("Get Weather"):
    with st.spinner("Fetching weather details..."):
        try:
            response = agent.invoke({"input": user_query})
        except Exception as e:
            st.error(f"Request failed: {e}")
        else:
            st.subheader("🌐 Agent Response")
            st.write(response["output"])
