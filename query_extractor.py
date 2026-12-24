
import json
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field


class PropertyQuery(BaseModel):
    location: str = Field(description="Property locality")
    bedrooms: int = Field(description="Number of bedrooms")
    area_sqft: float = Field(description="Property area in square feet")


def extract_property_details(query):

    llm = ChatOpenAI(
        model="gpt-4.1-mini",
        temperature=0
    )

    structured_llm = llm.with_structured_output(
        PropertyQuery
    )

    result = structured_llm.invoke(
        f"""
        Extract property details from this query.

        Identify:
        - Location
        - Number of bedrooms
        - Area in square feet

        Convert:
        - 2 BHK or 2 bedroom = 2
        - 1200 sq ft or 1200 sqft = 1200

        Do not invent missing information.
        If information is missing, return an extraction error.

        User query: {query}
        """
    )

    return {
        "location": result.location,
        "bedrooms": result.bedrooms,
        "area_sqft": result.area_sqft
    }
