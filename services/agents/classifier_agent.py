from services.chat_service import chat_service

class ClassifierAgent:

    async def classify(self, messages):
        prompt = f"""
You are an intent classifier.
Classify the user's latest query into ONLY one category:
1. conversational
   - greetings
   - casual chat
   - generic questions
   - follow-up clarifications
2. technical
   - coding
   - APIs
   - architecture
   - debugging
   - implementation
   - system design
3. insights
   - analytics
   - reports
   - trends
   - summaries
   - performance analysis
4. recommendation
   - suggestions
   - improvements
   - next best actions
   - guidance
Rules:
- Return only the category name
- No explanation
- Use the latest user intent
Conversation:
{messages}

"""
        result = await chat_service.get_chat_response(prompt)
        return result.strip().lower()