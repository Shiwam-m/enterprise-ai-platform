from pydantic import BaseModel, Field


class PromptRequest(BaseModel):
    """
    Request received from the forntend.
    """
    prompt: str=Field(
        ..., 
        min_length=1,
        description="User's image-generation request.",
        )
    
class PromptResponse(BaseModel):
   """ 
   Response returned by the Prompt Generation API. 
   """
   user_prompt: str 
   retrieved_context: str   
   final_prompt: str 
