# 🍳 Smart Chef Assistant

An intelligent cooking assistant powered by Microsoft AutoGen multi-agent framework that transforms your available ingredients into personalized recipes.

## 🌟 Features

- **📸 Image Recognition**: Upload photos of your refrigerator or pantry to automatically identify ingredients
- **🤖 Multi-Agent AI**: Coordinated AI agents for ingredient analysis, recipe generation, and quality evaluation
- **🍽️ Personalized Recipes**: Generate recipes tailored to your dietary restrictions, time constraints, and budget
- **⭐ Quality Assurance**: Built-in recipe critique and refinement system for optimal results
- **💰 Cost Estimation**: Estimate costs for additional ingredients needed
- **🌐 Web Interface**: Beautiful Streamlit-based user interface

## 🏗️ Architecture

The system uses a multi-agent architecture with specialized AI agents:

- **PantryAgent**: Analyzes uploaded images and identifies available ingredients
- **RecipeAgent**: Generates creative recipes based on available ingredients and constraints
- **CriticAgent**: Evaluates recipe quality and provides improvement feedback
- **Orchestrator**: Coordinates the workflow between agents

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI-compatible API access (configured for https://chat.cloudapi.vip/v1/)

### One-Click Startup (Recommended)

```bash
python start_chef.py
```

This intelligent startup script will:
- ✅ Check Python version compatibility
- ✅ Verify environment configuration  
- ✅ Install missing dependencies automatically
- ✅ Create necessary directories
- ✅ Run system validation tests
- ✅ Launch the Streamlit web interface

### Manual Setup (Alternative)

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   # Copy example environment file
   cp .env.example .env
   
   # Edit .env with your API key
   # API is pre-configured for https://chat.cloudapi.vip/v1/
   ```

3. **Run system tests**:
   ```bash
   python test_system.py
   ```

4. **Launch application**:
   ```bash
   streamlit run app/main_streamlit.py
   ```

5. **Open your browser** to `http://localhost:8501`

## 📋 Usage

### 1. Upload Images
- Take photos of your refrigerator, pantry, or ingredients
- Upload multiple images for comprehensive ingredient detection
- Supported formats: JPG, JPEG, PNG, WebP

### 2. Add Additional Ingredients
- List any ingredients not visible in photos
- Include ingredients you plan to purchase
- One ingredient per line

### 3. Set Preferences
- **Dietary Restrictions**: Vegetarian, vegan, gluten-free, etc.
- **Time Constraints**: Maximum preparation time
- **Budget Limits**: Maximum cost for additional ingredients
- **Cuisine Preferences**: Italian, Chinese, Mexican, etc.
- **Servings**: Number of people to serve

### 4. Generate Recipes
- Click "Generate Recipes" to start the AI processing
- The system will analyze ingredients, generate recipes, and evaluate quality
- Results include multiple recipe options with quality scores

### 5. Review Results
- Each recipe includes detailed instructions, ingredients, and nutritional info
- Quality scores help you choose the best options
- Approved recipes meet all your constraints and quality standards

## 🛠️ Configuration

### Environment Variables

The application uses the following environment variables (configured in `.env`):

```env
# API Configuration
OPENAI_API_BASE=https://api.456478.xyz/v1
OPENAI_API_KEY=sk-fS2UQZDWwchEMRTRLBUyF1tpVOuIxqS3sjmHhsBkk4MmsdgI
DEFAULT_MODEL=gpt-4o
VISION_MODEL=gpt-4o

# Application Settings
SESSION_TIMEOUT=3600
CACHE_ENABLED=true
LOG_LEVEL=INFO
MAX_RETRIES=3
REQUEST_TIMEOUT=30

# Data Persistence
DATA_DIR=./data
CACHE_DIR=./data/cache
SESSIONS_DIR=./data/sessions
LOGS_DIR=./data/logs

# Image Processing
MAX_IMAGE_SIZE=5242880  # 5MB
SUPPORTED_FORMATS=jpg,jpeg,png,webp
IMAGE_QUALITY=85
```

### Customization

- **Models**: Change `DEFAULT_MODEL` and `VISION_MODEL` to use different AI models
- **Timeouts**: Adjust `REQUEST_TIMEOUT` for slower/faster API responses
- **Image Processing**: Modify `MAX_IMAGE_SIZE` and `IMAGE_QUALITY` for different image handling
- **Logging**: Set `LOG_LEVEL` to DEBUG for detailed logging

## 📁 Project Structure

```
fridge-chef/
├── app/
│   ├── main_streamlit.py          # Streamlit UI entry point
│   ├── agents/
│   │   ├── orchestrator.py        # Multi-agent coordinator
│   │   ├── pantry_agent.py        # Ingredient analysis agent
│   │   ├── recipe_agent.py        # Recipe generation agent
│   │   └── critic_agent.py        # Recipe evaluation agent
│   ├── core/
│   │   ├── state.py               # State management and persistence
│   │   ├── json_schemas.py        # Pydantic data models
│   │   └── prompts.py             # AI prompts and templates
│   ├── llm/
│   │   ├── client.py              # LLM API client
│   │   └── tool_registry.py       # Tool registration and metadata
│   └── utils/
│       ├── io.py                  # Image processing utilities
│       ├── session.py             # Session management
│       └── logging_config.py      # Logging configuration
├── data/                          # Data storage (auto-created)
│   ├── sessions/                  # User session data
│   ├── cache/                     # LLM response cache
│   └── logs/                      # Application logs
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
└── README.md                      # This file
```

## 🔧 Development

### Adding New Features

1. **New Tools**: Add LLM tools in `app/llm/tool_registry.py`
2. **New Agents**: Create agents in `app/agents/` following existing patterns
3. **UI Components**: Modify `app/main_streamlit.py` for interface changes
4. **Data Models**: Add schemas in `app/core/json_schemas.py`

### Testing

```bash
# Run tests (when available)
pytest tests/

# Check code style
black app/
flake8 app/
```

### Logging

The application provides comprehensive logging:

- **Console Output**: Real-time application status
- **File Logs**: Detailed logs in `data/logs/`
- **Agent Conversations**: Separate log for multi-agent interactions
- **Error Tracking**: Dedicated error logs with full stack traces

## 🐛 Troubleshooting

### Common Issues

1. **API Key Issues**:
   - Verify your API key in `.env` file
   - Check API endpoint accessibility
   - Ensure sufficient API credits

2. **Image Processing Errors**:
   - Check image file formats (JPG, PNG, WebP supported)
   - Verify image file sizes (max 5MB by default)
   - Ensure images are not corrupted

3. **Memory Issues**:
   - Reduce image sizes or count
   - Clear cache in `data/cache/`
   - Restart the application

4. **Slow Processing**:
   - Check internet connection
   - Reduce number of recipes requested
   - Use smaller images

### Debug Mode

Enable debug logging by setting `LOG_LEVEL=DEBUG` in `.env`:

```env
LOG_LEVEL=DEBUG
```

This provides detailed information about:
- API requests and responses
- Image processing steps
- Agent decision-making
- State transitions

## 📊 Performance

### Optimization Tips

1. **Image Optimization**:
   - Use compressed images (JPEG with 85% quality)
   - Resize large images before upload
   - Limit to 3-5 images per session

2. **Caching**:
   - Enable caching with `CACHE_ENABLED=true`
   - Cache persists for 24 hours by default
   - Clear cache periodically for fresh results

3. **Session Management**:
   - Sessions auto-expire after 24 hours
   - Clean up old sessions regularly
   - Use session cleanup utilities

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Microsoft AutoGen**: Multi-agent framework
- **Streamlit**: Web interface framework
- **OpenAI**: Language model capabilities
- **Pillow & OpenCV**: Image processing libraries

## 📞 Support

For support and questions:

1. Check the troubleshooting section above
2. Review application logs in `data/logs/`
3. Create an issue in the repository
4. Check existing documentation and examples

---

**Happy Cooking! 🍳✨**
