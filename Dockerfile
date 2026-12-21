# Use the official Python 3.11 image as the base environment
FROM python:3.11

# Set the working directory inside the container to /app
# All subsequent commands will run from this folder
WORKDIR /app

# Copy requirements.txt from our project into the container
COPY requirements.txt .

# Install all the Python packages listed in requirements.txt
RUN pip install -r requirements.txt

# Copy all Python files the dashboard depends on
COPY Full_Data_Dashboard.py .
COPY scatter_plot.py .
COPY spider_chart.py .
COPY animated_graph.py .
COPY clean_csv.py .
COPY Cost_of_living_index.csv .

# Copy the merged dataset the dashboard reads from
COPY full_data.csv .

# When the container starts, launch the dashboard using panel serve
# --address 0.0.0.0 makes it accessible outside the container
# --port 5006 is the port the dashboard runs on
CMD ["panel", "serve", "Full_Data_Dashboard.py", "--address", "0.0.0.0", "--port", "5006"]