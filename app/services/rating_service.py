from typing import Dict, List, Optional
from datetime import datetime
from app.core.database import get_database
from app.models.rating import DocumentRating, RatingRequest
from app.services.llm_service import llm_service
from app.services.document_service import DocumentService
from bson import ObjectId
import json
import re

class RatingService:
    @staticmethod
    async def analyze_document(document_id: str, user_id: str, force_refresh: bool = False) -> Dict:
        """Analyze document and generate ratings"""
        print(f"RatingService: Starting analysis for document {document_id}, user {user_id}")
        db = await get_database()
        
        # Check if rating already exists
        if not force_refresh:
            existing_rating = await db.document_ratings.find_one({
                "document_id": document_id,
                "user_id": ObjectId(user_id)
            })
            if existing_rating:
                print(f"RatingService: Found existing rating for document {document_id}")
                return {
                    "document_id": document_id,
                    "rating": existing_rating["rating"],
                    "document_summary": existing_rating.get("document_summary", ""),
                    "recommendations": existing_rating.get("recommendations", []),
                    "cached": True
                }
        
        # Get document
        print(f"RatingService: Fetching document {document_id}")
        document = await DocumentService.get_document(document_id, user_id)
        if not document:
            print(f"RatingService: Document {document_id} not found")
            raise ValueError("Document not found")
        
        print(f"RatingService: Document found: {document}")
        print(f"RatingService: Document file_path: {getattr(document, 'file_path', 'None')}")
        print(f"RatingService: Document file_type: {getattr(document, 'file_type', 'None')}")
        
        # Extract text from document
        file_path = getattr(document, 'file_path', None)
        file_type = getattr(document, 'file_type', None)
        
        print(f"RatingService: Document attributes - file_path: {file_path}, file_type: {file_type}")
        print(f"RatingService: Document full object: {document.model_dump() if hasattr(document, 'model_dump') else document}")
        
        if not file_path:
            print(f"RatingService: Document has no file_path")
            # Try to get the raw document from database to see what fields exist
            db = await get_database()
            raw_doc = await db.documents.find_one({"_id": ObjectId(document_id)})
            print(f"RatingService: Raw document from DB: {raw_doc}")
            raise ValueError(f"Document has no file path. Available fields: {list(raw_doc.keys()) if raw_doc else 'None'}")
        
        print(f"RatingService: Extracting text from {file_path}")
        try:
            text = await DocumentService.extract_text(file_path, file_type)
            print(f"RatingService: Extracted {len(text)} characters of text")
        except Exception as e:
            print(f"RatingService: Text extraction failed: {e}")
            raise ValueError(f"Failed to extract text from document: {str(e)}")
        
        # Check if text is meaningful
        if len(text.strip()) < 100:
            print(f"RatingService: Document text too short ({len(text)} chars)")
            raise ValueError("Document content is too short for analysis")
        
        # Analyze with LLM
        print(f"RatingService: Starting LLM analysis")
        analysis_prompt = f"""
        Analyze this resume/document and provide ratings for the following categories on a scale of 1-10:
        
        Categories:
        1. Skills - Technical skills, software proficiency, languages, certifications
        2. Projects - Project quality, complexity, relevance, impact
        3. Experience - Work experience quality, duration, progression, responsibilities
        4. Education - Educational background, degrees, institutions, relevance
        
        Document text:
        {text[:8000]}  # Limit text length
        
        Please provide:
        1. A rating (1-10) for each category
        2. A brief summary of the document
        3. Specific recommendations for improvement
        4. Detailed feedback for each category
        
        Respond in JSON format:
        {{
            "skills": {{"rating": 8, "feedback": "Strong technical skills in Python and JavaScript"}},
            "projects": {{"rating": 7, "feedback": "Good project variety but could show more impact metrics"}},
            "experience": {{"rating": 6, "feedback": "Relevant experience but limited leadership roles"}},
            "education": {{"rating": 9, "feedback": "Excellent educational background from top institutions"}},
            "summary": "Software developer with 3 years of experience...",
            "recommendations": ["Add quantifiable achievements", "Include leadership examples"]
        }}
        """
        
        try:
            print(f"RatingService: Checking LLM service availability")
            # Quick test of LLM service with a simple request
            try:
                import aiohttp
                from app.core.config import settings
                
                # Test basic Ollama connection
                async with aiohttp.ClientSession() as session:
                    async with session.get(f"{settings.ollama_base_url}/api/version", timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status != 200:
                            print(f"RatingService: Ollama not responding: {response.status}")
                            raise Exception("Ollama service not running")
                        version = await response.json()
                        print(f"RatingService: Ollama running: {version}")
                
                # Test model availability
                async with aiohttp.ClientSession() as session:
                    async with session.post(f"{settings.ollama_base_url}/api/show", 
                                           json={"model": settings.ollama_model}, 
                                           timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status != 200:
                            print(f"RatingService: Model {settings.ollama_model} not available")
                            raise Exception(f"Model {settings.ollama_model} not found")
                        print(f"RatingService: Model {settings.ollama_model} available")
                        
            except Exception as conn_error:
                print(f"RatingService: LLM connection failed: {conn_error}")
                raise Exception(f"LLM service unavailable: {str(conn_error)}")
            
            print(f"RatingService: LLM service available, sending prompt")
            import asyncio
            # Add timeout to LLM call
            response = await asyncio.wait_for(
                llm_service.generate_response(
                    query=analysis_prompt,
                    context=[],
                    chat_history=[]
                ),
                timeout=60.0  # 60 second timeout
            )
            print(f"RatingService: LLM response received, length: {len(response)}")
            
            # Parse JSON response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if not json_match:
                print(f"RatingService: No JSON found in LLM response: {response[:500]}...")
                raise ValueError("Could not parse LLM response as JSON")
            
            try:
                analysis_data = json.loads(json_match.group())
                print(f"RatingService: Successfully parsed JSON: {list(analysis_data.keys())}")
            except json.JSONDecodeError as e:
                print(f"RatingService: JSON decode error: {e}")
                print(f"RatingService: Attempted JSON: {json_match.group()[:500]}...")
                raise ValueError(f"Invalid JSON in LLM response: {str(e)}")
            
            # Validate required fields and structure
            required_categories = ["skills", "projects", "experience", "education"]
            for category in required_categories:
                if category not in analysis_data:
                    print(f"RatingService: Missing category {category} in analysis")
                    raise ValueError(f"Missing required category: {category}")
                
                if not isinstance(analysis_data[category], dict):
                    print(f"RatingService: Category {category} is not a dictionary: {type(analysis_data[category])}")
                    raise ValueError(f"Invalid category format for {category}")
                
                if "rating" not in analysis_data[category]:
                    print(f"RatingService: Missing rating in category {category}")
                    raise ValueError(f"Missing rating in category: {category}")
            
            print(f"RatingService: All categories validated successfully")
            
        except Exception as llm_error:
            print(f"RatingService: LLM analysis failed: {llm_error}")
            # Fallback to basic analysis without LLM
            print(f"RatingService: Using fallback analysis")
            
            # Enhanced keyword-based analysis with specific feedback
            text_lower = text.lower()
            skills_score = 5
            projects_score = 5
            experience_score = 5
            education_score = 5
            
            skills_feedback = []
            projects_feedback = []
            experience_feedback = []
            education_feedback = []
            
            # Enhanced Skills Analysis
            tech_skills = ['python', 'javascript', 'java', 'react', 'node', 'sql', 'html', 'css', 'typescript', 'angular', 'vue']
            cloud_skills = ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform']
            data_skills = ['machine learning', 'data analysis', 'pandas', 'numpy', 'tensorflow', 'pytorch']
            
            found_tech = [skill for skill in tech_skills if skill in text_lower]
            found_cloud = [skill for skill in cloud_skills if skill in text_lower]
            found_data = [skill for skill in data_skills if skill in text_lower]
            
            if found_tech:
                skills_score += min(len(found_tech), 3)
                skills_feedback.append(f"Strong technical skills in {', '.join(found_tech[:3])}")
            else:
                skills_feedback.append("Technical skills not clearly specified")
            
            if found_cloud:
                skills_score += 1
                skills_feedback.append(f"Cloud experience with {', '.join(found_cloud)}")
            
            if found_data:
                skills_score += 1
                skills_feedback.append(f"Data science knowledge in {', '.join(found_data)}")
            
            # Enhanced Projects Analysis
            project_keywords = ['project', 'developed', 'built', 'created', 'designed', 'implemented', 'launched']
            impact_keywords = ['increased', 'improved', 'reduced', 'optimized', 'achieved', 'generated']
            tech_keywords = ['web', 'mobile', 'api', 'database', 'system', 'application']
            
            project_count = len([kw for kw in project_keywords if kw in text_lower])
            impact_count = len([kw for kw in impact_keywords if kw in text_lower])
            tech_count = len([kw for kw in tech_keywords if kw in text_lower])
            
            if project_count >= 3:
                projects_score += 2
                projects_feedback.append("Good project experience with multiple implementations")
            elif project_count >= 1:
                projects_score += 1
                projects_feedback.append("Some project experience mentioned")
            
            if impact_count >= 2:
                projects_score += 1
                projects_feedback.append("Projects show measurable impact")
            else:
                projects_feedback.append("Consider adding quantifiable achievements to projects")
            
            if tech_count >= 2:
                projects_score += 1
                projects_feedback.append("Diverse technical project experience")
            
            # Enhanced Experience Analysis
            exp_keywords = ['experience', 'work', 'job', 'position', 'role', 'employment']
            senior_keywords = ['senior', 'lead', 'manager', 'head', 'principal', 'architect']
            duration_keywords = ['year', 'years', 'month', 'months']
            
            exp_count = len([kw for kw in exp_keywords if kw in text_lower])
            senior_count = len([kw for kw in senior_keywords if kw in text_lower])
            duration_count = len([kw for kw in duration_keywords if kw in text_lower])
            
            if exp_count >= 3:
                experience_score += 2
                experience_feedback.append("Clear work experience detailed")
            else:
                experience_feedback.append("Work experience needs more detail")
            
            if senior_count >= 1:
                experience_score += 2
                experience_feedback.append("Leadership or senior level experience indicated")
            else:
                experience_feedback.append("Consider highlighting leadership roles")
            
            if duration_count >= 2:
                experience_score += 1
                experience_feedback.append("Good duration details provided")
            
            # Enhanced Education Analysis
            edu_keywords = ['education', 'university', 'college', 'degree', 'bachelor', 'master', 'phd']
            degree_types = ['bachelor', 'master', 'phd', 'associate', 'diploma', 'certification']
            institution_keywords = ['university', 'college', 'institute', 'academy']
            
            edu_count = len([kw for kw in edu_keywords if kw in text_lower])
            degree_count = len([dt for dt in degree_types if dt in text_lower])
            institution_count = len([ik for ik in institution_keywords if ik in text_lower])
            
            if edu_count >= 3:
                education_score += 2
                education_feedback.append("Comprehensive educational background")
            elif edu_count >= 1:
                education_score += 1
                education_feedback.append("Basic education information provided")
            
            if degree_count >= 2:
                education_score += 1
                education_feedback.append("Multiple degrees or certifications")
            
            if institution_count >= 1:
                education_score += 1
                education_feedback.append("Named educational institutions")
            
            # Cap scores at 10
            skills_score = min(skills_score, 10)
            projects_score = min(projects_score, 10)
            experience_score = min(experience_score, 10)
            education_score = min(education_score, 10)
            
            # Generate specific feedback for each category
            skills_feedback_text = "; ".join(skills_feedback) if skills_feedback else "Skills section needs more specific technical details"
            projects_feedback_text = "; ".join(projects_feedback) if projects_feedback else "Projects section needs more detail on achievements"
            experience_feedback_text = "; ".join(experience_feedback) if experience_feedback else "Experience section requires more comprehensive information"
            education_feedback_text = "; ".join(education_feedback) if education_feedback else "Education section needs more specific details"
            
            # Generate specific recommendations based on analysis
            recommendations = []
            if skills_score < 7:
                recommendations.append("Add specific technical skills and technologies with proficiency levels")
            if projects_score < 7:
                recommendations.append("Include quantifiable achievements and impact metrics for projects")
            if experience_score < 7:
                recommendations.append("Detail leadership roles and career progression")
            if education_score < 7:
                recommendations.append("Specify degrees, institutions, and graduation dates")
            
            if len(recommendations) == 0:
                recommendations = ["Consider adding more specific achievements and metrics", "Include technical certifications and online courses"]
            
            analysis_data = {
                "skills": {
                    "rating": skills_score,
                    "feedback": skills_feedback_text
                },
                "projects": {
                    "rating": projects_score,
                    "feedback": projects_feedback_text
                },
                "experience": {
                    "rating": experience_score,
                    "feedback": experience_feedback_text
                },
                "education": {
                    "rating": education_score,
                    "feedback": education_feedback_text
                },
                "summary": f"Enhanced analysis of {len(text)} characters document. Found {len(found_tech)} technical skills, {project_count} project indicators, {exp_count} experience indicators, and {edu_count} education indicators.",
                "recommendations": recommendations
            }
            
            # Validate required fields and structure
            required_categories = ["skills", "projects", "experience", "education"]
            for category in required_categories:
                if category not in analysis_data:
                    print(f"RatingService: Missing category {category} in analysis")
                    raise ValueError(f"Missing required category: {category}")
                
                if not isinstance(analysis_data[category], dict):
                    print(f"RatingService: Category {category} is not a dictionary: {type(analysis_data[category])}")
                    raise ValueError(f"Invalid category format for {category}")
                
                if "rating" not in analysis_data[category]:
                    print(f"RatingService: Missing rating in category {category}")
                    raise ValueError(f"Missing rating in category: {category}")
            
            print(f"RatingService: All categories validated successfully")
            
            # Calculate weighted overall score
            weights = {"skills": 0.3, "projects": 0.25, "experience": 0.25, "education": 0.2}
            overall_score = sum(
                analysis_data[category]["rating"] * weight
                for category, weight in weights.items()
            )
            
            # Create rating object
            rating = DocumentRating(
                skills=analysis_data["skills"]["rating"],
                projects=analysis_data["projects"]["rating"],
                experience=analysis_data["experience"]["rating"],
                education=analysis_data["education"]["rating"],
                overall_score=round(overall_score, 2),
                feedback=json.dumps({
                    "skills": analysis_data["skills"].get("feedback", ""),
                    "projects": analysis_data["projects"].get("feedback", ""),
                    "experience": analysis_data["experience"].get("feedback", ""),
                    "education": analysis_data["education"].get("feedback", "")
                })
            )
            
            print(f"RatingService: Created rating with overall score: {overall_score}")
            
            # Save rating to database
            rating_doc = {
                "document_id": document_id,
                "user_id": ObjectId(user_id),
                "rating": rating.model_dump(),
                "document_summary": analysis_data.get("summary", ""),
                "recommendations": analysis_data.get("recommendations", []),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            await db.document_ratings.replace_one(
                {"document_id": document_id, "user_id": ObjectId(user_id)},
                rating_doc,
                upsert=True
            )
            print(f"RatingService: Saved rating to database")
            
            return {
                "document_id": document_id,
                "rating": rating.model_dump(),
                "document_summary": analysis_data.get("summary", ""),
                "recommendations": analysis_data.get("recommendations", []),
                "cached": False
            }
            
        except Exception as e:
            print(f"RatingService: Analysis failed: {e}")
            # Return default ratings if analysis fails
            default_rating = DocumentRating(
                skills=5,
                projects=5,
                experience=5,
                education=5,
                overall_score=5.0,
                feedback=f"Analysis failed: {str(e)}"
            )
            
            return {
                "document_id": document_id,
                "rating": default_rating.model_dump(),
                "document_summary": f"Analysis failed: {str(e)}",
                "recommendations": ["Please try re-uploading the document or check if it contains resume content"],
                "cached": False,
                "error": str(e)
            }
    
    @staticmethod
    async def get_document_ratings(user_id: str) -> List[Dict]:
        """Get all document ratings for a user"""
        db = await get_database()
        
        cursor = db.document_ratings.find({
            "user_id": ObjectId(user_id)
        }).sort("updated_at", -1)
        
        ratings = []
        async for rating_doc in cursor:
            # Get document info
            document = await DocumentService.get_document(
                rating_doc["document_id"], 
                user_id
            )
            
            if document:
                ratings.append({
                    "document_id": rating_doc["document_id"],
                    "document_title": document.original_filename,
                    "rating": rating_doc["rating"],
                    "document_summary": rating_doc.get("document_summary", ""),
                    "recommendations": rating_doc.get("recommendations", []),
                    "updated_at": rating_doc["updated_at"]
                })
        
        return ratings
    
    @staticmethod
    async def delete_document_rating(document_id: str, user_id: str) -> bool:
        """Delete rating for a specific document"""
        db = await get_database()
        
        result = await db.document_ratings.delete_one({
            "document_id": document_id,
            "user_id": ObjectId(user_id)
        })
        
        return result.deleted_count > 0
