Local Chess Application
-----------------------

This program requires PYTHON 3.12 or higher and the 'dearpygui' libary, which can be installed via the following command:
'pip install dearpygui' or (depending on your system) using pipx: 'pipx install dearpygui'

Should you get the error '/usr/bin/python3^M: bad interpreter: No such file or directory' when executing chess.py,
the following command will resolve this problem: 'sed -i -e 's/\r$//' chess.py'

You might need to change the path to the config file in 'chess.py' in the 'main' function at the very bottom.
Additionally you might need to change the path the chess pieces folder within 'config.json'

Should you want to swap out the textures of the chess pieces replace the files within the specified folder. Accepted formats are 'jpg', 'jpeg', 'png' and 'bmp'. 
The textures need to have the same name as the deafault textures up until the file extension.
