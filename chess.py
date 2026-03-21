#!/usr/bin/python3

### TO DO: saving/loading games
import dearpygui.dearpygui as dpg
import json
import os
import copy
import time


dpg.create_context()


class Config:
    @staticmethod
    def load(_filename) -> None:
        try:
            Config.filename = _filename
            file = open(_filename, 'r')
            Config.data = json.load(file)
            file.close()

            existing_variables = dir(Config)
            for i in Config.data:
                if (not i in existing_variables):  # an existing variable must not be overwritten
                    try:
                        exec('Config.' + i + ' = Config.data[i]')
                    except Exception as e:
                        print(f"'{i}' is not a valid variable name")
                        print(e)
                        print("fish1")
                else:
                    print(f"the name '{i}' is already used in this scope")

        except Exception as e:
            print(e)
            print("fish2")

    filename = ""
    data = {}


class Log:
    @staticmethod
    def setup():
        pass

    print_messages = True
    write_messages_to_file = False


class Textures:
    @staticmethod
    def load() -> None:
        try:
            texture_dictionary = os.listdir(Config.chess_pieces_folder)
            for i in texture_dictionary:
                try:
                    width, height, channels, data = dpg.load_image( os.path.join(Config.chess_pieces_folder, i) )
                    key = (width, height, i.rsplit('.',1)[0])
                    # in case mulitple files share the same name before the file extension
                    if( Textures.does_texture_name_exist(i) == False ):
                        Textures.data[key] = dpg.generate_uuid()
                        with dpg.texture_registry():
                            dpg.add_static_texture(width, height, data, tag=Textures.data[key])
                except Exception as e:
                    print("fck")
        except Exception as e:
            print(e)

    @staticmethod
    def get_texture_tag(name) -> int:
        for i in Textures.data:
            if (i[2] == name):
                return Textures.data[i]  # this gets the tag
        raise Exception("invalid texture tag")

    @staticmethod
    def get_dimensions(texture) -> tuple[int, int]:
        for key in Textures.data:
            if (Textures.data[key] == texture):
                return (key[0], key[1])
        raise Exception("invalid texture tag")

    @staticmethod
    def does_texture_tag_exist(texture: int) -> bool:
        for i in Textures.data.values():
            if (i == texture):
                return True
        return False

    @staticmethod
    def does_texture_name_exist(texture: str) -> bool:
        for a in Textures.data.keys():
            if (a[2] == texture):
                return True
        return False

    data = {}  # key is used for the dimensions of the image, the value for the dpg tag


class PromotionPopup:
    @staticmethod
    def setup(parent_tag : int):
        PromotionPopup.parent_tag = parent_tag
        with dpg.popup(parent_tag, modal=True, tag=PromotionPopup.main_tag, ):
            dpg.add_text("Promote to")
            dpg.add_button(label="Rook", callback=PromotionPopup.rook)
            dpg.add_button(label="Queen", callback=PromotionPopup.queen)
            dpg.add_button(label="Bishop", callback=PromotionPopup.bishop)
            dpg.add_button(label="Knight", callback=PromotionPopup.knight)

    @staticmethod
    def on_close():
        dpg.configure_item(item=PromotionPopup.main_tag, show=True)        

    @staticmethod
    def end_promotion() -> None:
        PromotionPopup.piece.move(PromotionPopup.new_position)
        PromotionPopup.buffer = ""

    # the move function calls this and breaks; this 'opens' the popup. when a button is clicked
    # the end_promotion_function is run which calls the move function back, this time the piece promotes to the piece specified by the user
    @staticmethod 
    def start_promotion(piece, new_position) -> None:
        PromotionPopup.piece = piece
        PromotionPopup.new_position = new_position
        dpg.configure_item(item=PromotionPopup.main_tag, show=True)
        

    @staticmethod
    def rook(callback,sender) -> None:
        PromotionPopup.buffer = "rook"
        dpg.configure_item(item=PromotionPopup.main_tag, show=False)
        PromotionPopup.end_promotion()

    @staticmethod
    def queen(callback,sender) -> None:
        PromotionPopup.buffer = "queen"
        dpg.configure_item(item=PromotionPopup.main_tag, show=False)
        PromotionPopup.end_promotion()

    @staticmethod
    def bishop(callback,sender) -> None:
        PromotionPopup.buffer = "bishop"
        dpg.configure_item(item=PromotionPopup.main_tag, show=False)
        PromotionPopup.end_promotion()

    @staticmethod
    def knight(callback,sender) -> None:
        PromotionPopup.buffer = "knight"
        dpg.configure_item(item=PromotionPopup.main_tag, show=False)
        PromotionPopup.end_promotion()

    buffer : str = ""
    parent_tag : int
    main_tag : int = dpg.generate_uuid()
    piece : any
    new_position : tuple[int,int]


class Piece:
    # position represent first row ( 'a' through 'h' ), then column ( 1 through 8 )
    def __init__(self, parent, name, position: tuple[int, int], white=True) -> None:
        self.parent_tag = parent
        self.setup_piece(name, position, white)

    def setup_piece(self, name, position: tuple[int, int], white):
        self.white = white

        if (  position[0] > 0 and position[0] <= Config.chess_board_fields_per_axis and position[1] > 0 and position[1] <= Config.chess_board_fields_per_axis  ):
            self.column, self.row = position
        else:
            raise Exception("invalid position")

        texture = ""
        if(name == "pawn"):
            self.name = "pawn"
            self.points = 1
            self.get_move_function = self.get_pawn_moves

            texture = "white-pawn"
            if( white == False ):
                texture = "black-pawn"


        elif(name == "rook"):
            self.name = "rook"
            self.points = 5
            self.get_move_function = self.get_rook_moves

            texture = "white-rook"
            if( white == False ):
                texture = "black-rook"


        elif(name == "bishop"):
            self.name = "bishop"
            self.points = 3
            self.get_move_function = self.get_bishop_moves

            texture = "white-bishop"
            if( self.white == False ):
                texture = "black-bishop"

        elif (name == "queen"):
            self.name = "queen"
            self.points = 9
            self.get_move_function = self.get_queen_moves

            texture = "white-queen"
            if (self.white == False):
                texture = "black-queen"


        elif (name == "knight"):
            self.name = "knight"
            self.points = 3
            self.get_move_function = self.get_knight_moves

            texture = "white-knight"
            if (self.white == False):
                texture = "black-knight"


        elif (name == "king"):
            self.name = "king"
            self.points = 0
            self.get_move_function = self.get_king_moves

            texture = "white-king"
            if( self.white == False):
                texture = "black-king"


        else:
            raise Exception("invalid piece")

        if (  Textures.does_texture_name_exist( texture )  ):
            self.texture = Textures.get_texture_tag( texture )

        else:
            raise Exception( f"texture '{texture}' does not exist" )


    def move(self, new_position = (0, 0), register_move=True) -> None:
        def flip(val : int) -> int:
            return 1 - val + Config.chess_board_fields_per_axis
        # promoting pawns
        promotion_row = 1
        if( self.white == False ):
            promotion_row = Config.chess_board_fields_per_axis
        # promoting the actual pawn
        if( self.name == "pawn" and new_position[1] == promotion_row ):
            if( PromotionPopup.buffer == "" ):
                PromotionPopup.start_promotion(self, new_position)
                return
            else:
                self.setup_piece(name=PromotionPopup.buffer, position=new_position, white=self.white)

        capture = False # saves the actions for the notation
        en_passant = False
        # en passant
        pawn_row = 4 # rank at which a pawn could be captured
        move_row = 3 # rank to which a pawn capturing en passant would move to
        if( self.white == False ):
            pawn_row = flip(pawn_row)
            move_row = flip(move_row)
        # capturing en passant
        if( self.name == "pawn" and self.row == pawn_row and abs(new_position[0] - self.column) == 1 and new_position[1] == move_row and Board.chess_piece_on_square(position=(new_position[0], self.row), white=not self.white) ):
            buffer = Board.chess_piece_on_square(  position=( new_position[0], self.row ), white=not self.white )
            Board.pieces[buffer].render( delete_old=True, render_new=False )
            Board.pieces.remove( Board.pieces[buffer] )
            capture = True
            en_passant = True

        # move rook for castling
        castle = False
        if( self.name == "king" and abs( self.column - new_position[0] ) == 2 ):
            rooks = GameNotation.starting_position[ list(["black","white"]) [ int(self.white) ] ]["rook"]
            for i in rooks:
                # this checks whether the rook is in the same "direction" as the kings move two squares to the left
                if(  ( GameNotation.notation_to_numbers(i)[0] - self.column )  /  ( new_position[0] - self.column ) > 0 ):
                    buffer = Board.chess_piece_on_square( position=GameNotation.notation_to_numbers(i), white=self.white )
                    Board.pieces[buffer].move( (self.column - int((self.column - new_position[0]) / 2), self.row), False )
                    castle = True

        old_position = ( self.column, self.row )

        self.column, self.row = new_position
        self.render( offset = Board.current_board_coordinates[0], dimension = Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0], render_new=True, delete_old=True )

        if( Board.chess_piece_on_square(  position=(self.column, self.row), white=(not self.white) ) != None  ): # capturing piece
            buffer = Board.chess_piece_on_square(  position=( self.column, self.row ), white=not self.white )
            if( Board.pieces[buffer].name == "king" ):
                print("you captured the king!!")
            Board.pieces[buffer].render( delete_old=True, render_new=False )
            Board.pieces.remove( Board.pieces[buffer] )
            capture = True

        check = False # for notation
        mate = False
        buffer = Board.check_for_legal_moves(not self.white)
        if( Board.check_for_checks( not self.white ) ):
            check = True
            # check for checkmate
            if( buffer == False ): 
                print(f"checkmate for king")
                EndOfGame.show(f"Checkmate for { list(["black","white"]) [int(not self.white)] }")
                mate = True
            else:
                print(f"check")
                

        else: # stalemate
            if( buffer == False ):
                print(f"stalemate")
                EndOfGame.show(f"Stalemate\n{ list(["Black","White"]) [int(not self.white)] } king has no legal move")

        # checking for insufficient mating material
        if(capture == True):
            white_material_sum = sum([f.points  for f in Board.pieces  if f.white == True])
            black_material_sum = sum([f.points  for f in Board.pieces  if f.white == False])
            # if both sides have 3 points worth in material they may both have a single knight or bishop respectively
            # if they have 2 or 1 points, they have (a) pawn(s), which can promote and suffice to deliver a checkmate
            if( white_material_sum == 3 and black_material_sum == 3 ):
                # a pawn can promote and provides sufficient checkmating material
                if( not "pawn" in [f.name for f in Board.pieces] ):
                    print(f"insufficient mating material")
                    EndOfGame.show(f"Stalemate\nInsufficient mating material")

        # 50 move rule
        if( len(GameNotation.moves) >= Config.n_move_stalemate_requirement ):
            relevant_moves = GameNotation.moves[-Config.n_move_stalemate_requirement:]
            for i in range(len(relevant_moves)):
                if( relevant_moves[i].name == "pawn" ):
                    break
                if( relevant_moves[i].capture == True ):
                    break
                if( i == len(relevant_moves) - 1 ):
                    print(f"{Config.n_move_stalemate_requirement}-move rule stalemate")
                    EnfOfGame.show(f"{Config.n_move_stalemate_requirement}-move rule stalemate")
            pass


        if(register_move == True):
            GameNotation.register_move( piece=self, old_position=old_position, new_position=new_position, capture=capture, check=check, mate=mate, en_passant=en_passant, castle=castle )

            # threefold repetition stalemate (the position gets repeated three times)
            if( len(GameNotation.moves) > Config.position_repetition_requirenenment ):
                counter = 1 # the position already exists once. it's the current one
                current_pos = GameNotation.moves[-1].current_board_position
                for i in range(len(GameNotation.moves)-1):
                    if( GameNotation.moves[i].current_board_position == current_pos ):
                        counter += 1
                    if( counter >= Config.position_repetition_requirenenment ):
                        print("repetion stalemate")
                        EndOfGame.show("Stalemate\nThreefold repetition")
                        break


    def get_moves(self, pieces_list : list | None = None) -> list:
        if(pieces_list == None):
            pieces_list = Board.pieces

        possible_moves = (self.get_move_function)(pieces_list) # function pointer
        moves = []

        # getting the index of the own piece
        buffer = Board.chess_piece_on_square( position=(self.column, self.row), white=self.white )

        for i in possible_moves:
            if(   Board.is_move_legal(  playing_party=self.white, piece=buffer, new_position=i  )   ):
                moves.append(i)

        return moves

    def get_unchecked_moves(self, pieces_list : list | None = None) -> list:
        if(pieces_list == None):
            pieces_list = Board.pieces
        return (self.get_move_function)(pieces_list=pieces_list) # function pointer

    def get_pawn_moves(self, pieces_list : list) -> list:
        moves = []  # used to save all possible moves for return
        move_direction = 1
        starting_row = 2
        promotion_row = 8
        if (self.white == True):  # chess boards are indexed from the bottom left; this program indexes from the top left
            move_direction = -1
            starting_row = 7
            promotion_row = 1

        def flip(start : int, end : int, value : int) -> int:
            return start - value + end

        # en passant
        if( GameNotation.get_last_move() != None ): # checks if there was a move prior
            last_move = GameNotation.get_last_move()
            # the last piece that moved has to be a pawn, that moved from his starting row two steps forward next (difference between the two columns has to be 1) to the pawn on the same rank (row)
            if( last_move.name == "pawn" and last_move.color != self.white and last_move.old_position[1] == flip(1, Config.chess_board_fields_per_axis, starting_row)
                    and last_move.new_position[1] == flip(1, Config.chess_board_fields_per_axis, starting_row + 2 * move_direction) and abs(self.column - last_move.old_position[0]) == 1 and self.row == flip(1, Config.chess_board_fields_per_axis, starting_row + move_direction * 2)  ):
                moves.append((last_move.new_position[0], last_move.new_position[1] + move_direction))

        # one step forward
        if (  self.row != promotion_row and Board.chess_piece_on_square( position=( self.column, self.row + move_direction ), white=None, pieces_list=pieces_list ) is None  ):
            moves.append((self.column, self.row + move_direction))

        # if the pawn is at the starting square it's allowed to move two steps forward. If 'len(moves) == 1'
        # then the pawn can step one 1 field forward, which means that this field is clear
        if (self.row == starting_row and len(moves) == 1 and Board.chess_piece_on_square( position=( self.column, self.row + move_direction * 2), white=None, pieces_list=pieces_list ) is None):
            moves.append((self.column, starting_row + 2 * move_direction))

        # capturing to the front right
        if( Board.chess_piece_on_square(position=(self.column + 1, self.row + move_direction), white=not self.white, pieces_list=pieces_list) != None ):
            moves.append((self.column + 1, self.row + move_direction))

        # capturing to the front left
        if( Board.chess_piece_on_square(position=(self.column - 1, self.row + move_direction), white=not self.white, pieces_list=pieces_list) != None ):
            moves.append((self.column - 1, self.row + move_direction))

        return moves

    def get_directional_moves(self, direction : tuple[int, int], pieces_list : list) -> list:
        # the direction tuple notes the x(column) interval and the y(row) interval for a single 'step' which can be repeated until either reaching the end of the board or another piece
        moves = []

        x = self.column + direction[0]
        y = self.row + direction[1]
        while(  Board.legal_position( (x,y) )  ): # as long as x and y remain inside the board
            # there is no piece on the current square
            if (Board.chess_piece_on_square(position=(x,y), white=None, pieces_list=pieces_list) == None):
                moves.append( (x,y) )
            else:  # there is a piece on that square
                if (Board.chess_piece_on_square(position=(x,y), white=self.white, pieces_list=pieces_list) != None): # the piece on that square has the same color as 'self'-piece does
                    break
                else: # this piece is of a different color and can be captured, but not moved past
                    moves.append( (x,y) )
                    break

            x += direction[0]
            y += direction[1]
        return moves

    def get_rook_moves(self, pieces_list : list) -> list:
        moves = []
        moves.extend(  self.get_directional_moves(( 0, 1), pieces_list)  )
        moves.extend(  self.get_directional_moves(( 0,-1), pieces_list)  )
        moves.extend(  self.get_directional_moves(( 1, 0), pieces_list)  )
        moves.extend(  self.get_directional_moves((-1, 0), pieces_list)  )
        return moves


    def get_bishop_moves(self, pieces_list : list) -> list:
        moves = []
        moves.extend(  self.get_directional_moves((-1, 1), pieces_list)  )
        moves.extend(  self.get_directional_moves(( 1,-1), pieces_list)  )
        moves.extend(  self.get_directional_moves(( 1, 1), pieces_list)  )
        moves.extend(  self.get_directional_moves((-1,-1), pieces_list)  )
        return moves


    def get_queen_moves(self, pieces_list : list) -> list:
        moves = []
        moves.extend( self.get_bishop_moves(pieces_list) )
        moves.extend( self.get_rook_moves(pieces_list) )
        return moves


    def get_knight_moves(self, pieces_list : list) -> list:
        possible_moves = [(1,2),(1,-2),(-1,2),(-1,-2),(2,1),(2,-1),(-2,1),(-2,-1)]
        moves = []
        for x,y in possible_moves:
            # checks for pieces of the same color on the squares possible to move to
            if( Board.chess_piece_on_square( position= ( self.column + x, self.row + y ) , white=self.white, pieces_list=pieces_list ) is None and Board.legal_position( (self.column + x,self.row + y) ) ):
                moves.append( ( self.column + x, self.row + y ) )
            pass

        return moves


    def get_king_moves(self, pieces_list : list) -> list:
        possible_moves = [  (0,-1), (1,-1), (1,0), (1,1), (0,1), (-1,-1), (-1,0), (-1,1)  ]
        moves = []

        # castling
        color = ["black", "white"]
        list_of_rooks = [(f.column, f.row) for f in pieces_list if f.name == "rook" and f.white == self.white]  # current rook positions
        starting_rooks = [ GameNotation.notation_to_numbers(f)   for f in GameNotation.starting_position[color[int(self.white)]]["rook"]  ] # starting positions of rooks
        # checking if king is at his starting square and whether it is in check
        if( GameNotation.notation_to_numbers( GameNotation.starting_position[color[int(self.white)]]["king"][0] ) == Board.get_king_position(self.white) and Board.check_for_checks(self.white) == False):
            for i in list_of_rooks:
                # rook is at A starting square
                if( i in starting_rooks ):
                    buffer = Board.chess_piece_on_square(position=i, white=self.white)
                    # rook needs to be on the same rank as the king
                    if( self.row == i[1] ):
                        # column interval used as a directional flag, 1 -> to the right; -1 -> to the left
                        column_interval = 0
                        if( self.column > i[0] ):
                            column_interval = -1
                        elif( self.column < i[0] ):
                            column_interval = 1
                        else:
                            raise Exception("two pieces are stuck inside one another")
                        x = self.column + column_interval
                        while( Board.legal_position( (x, self.row) ) and Board.chess_piece_on_square( position=(x, self.row), white = self.white ) is None ):
                            x += column_interval
                            if( x == i[0] and abs(x-self.column) >= 2):
                                possible_moves.append( (column_interval * 2, 0) )
                                break
                                

        for x,y in possible_moves:
            # checking if there is a piece of the own color and if the position remains "on" the chess board
            if( Board.legal_position( (self.column + x,  self.row + y ) ) and Board.chess_piece_on_square( position= (self.column+x,self.row+y), white=self.white, pieces_list=pieces_list ) is None ):
                moves.append( ( self.column + x,  self.row + y ) )

        return moves


    def render(self, offset=(0, 0), dimension=100, delete_old=True, render_new=True) -> None:
        if (delete_old == True):
            if (dpg.does_item_exist(self.rendered_image_tag)):
                dpg.delete_item(self.rendered_image_tag)

        if (render_new == True):
            if (not Textures.does_texture_tag_exist(self.texture)):
                return None

            field_size = (dimension / Config.chess_board_fields_per_axis)
            # adjusting offset to (0,0) of the piece's current playing field
            offset = (offset[0] + (self.column - 1) * field_size, offset[1] + (self.row - 1) * field_size)

            # adjusting offset and field_size to the "usable" part of the chess field (defined in 'config.json')
            offset = (offset[0] + field_size * (1-Config.chess_piece_allowed_relative_space)/2, offset[1] + field_size * (1-Config.chess_piece_allowed_relative_space)/2)
            field_size *= Config.chess_piece_allowed_relative_space

            width, height = Textures.get_dimensions(self.texture)

            # the bigger edge relative to field size determines how much the image has to be shrunk
            buffer = max(width, height) / field_size
            width /= buffer
            height /= buffer

            # centering image in usable box
            offset = (int(offset[0] + (field_size - width) / 2), int(offset[1] + (field_size - height) / 2))

            self.rendered_image_tag = dpg.generate_uuid()
            dpg.draw_image(pmin=offset, pmax=(offset[0] + width, offset[1] + height), texture_tag=self.texture,
                           parent=self.parent_tag, uv_min=(0, 0), uv_max=(1, 1), tag=self.rendered_image_tag)

    parent_tag: int # tag of the dpg item, which the instance should draw itself onto
    rendered_image_tag = 0
    white: bool = True # True means white, False black
    name: str = ""  # king, queen, etc.
    texture: int = 0  # saves the tag of the texture
    column = 0 # from 1 to (usually) 8, as defined in conf; normally denoted by letters from 'A' to 'H'
    row = 0 # from 1(top) to (usually) 8(bottom), as defined in conf; this is flipped compared to the "normal" notation
    points: int = 1  # Worth in points of the piece;   pawn : 1 (point), knight&bishop 3, rook : 5, queen : 9
    get_move_function = get_pawn_moves # function pointer


# used to save the moves made in the current game
class GameNotation:
    class Move:
        def __init__(self, name : str, color : bool, position : tuple, new_position : tuple, capture : bool, check : bool, mate : bool,
             en_passant : bool, castle : bool, create_position : bool = True, pieces_list : list | None = None):
            if(pieces_list == None):
                pieces_list = Board.pieces
            if(create_position == True):
                colors = [ "black", "white" ]
                self.current_board_position = { "white" : {"pawn" : [], "rook" : [], "knight" : [], "bishop" : [], "queen" : [], "king" : []},
                                                "black" : {"pawn" : [], "rook" : [], "knight" : [], "bishop" : [], "queen" : [], "king" : []} }
                for i in pieces_list:
                    self.current_board_position[ colors[int(i.white)] ][i.name].append( GameNotation.number_to_notation((i.column, i.row)) )

            self.name = name
            self.color = color
            self.old_position = position
            self.new_position = new_position
            self.capture = capture
            self.check = check
            self.mate = mate
            self.en_passant = en_passant
            self.castle = castle
            self.generate_notation()
        def generate_notation(self) -> str:
            self.notation = ""

            # adding the name of the piece
            if( self.name != "pawn" ):
                if( self.name == "knight" ):
                    self.notation = "N"
                else:
                    self.notation = self.name[0].upper()

            if( self.capture == True ):
                self.notation += 'x'

            if( self.mate == True ):
                self.notation += '#'

            self.notation += GameNotation.number_to_notation(self.new_position)

            if( self.check == True and self.mate == False ):
                self.notation += '+'

            # castling involves a king moving two steps to the left or right
            if( self.name == "king" and abs( self.new_position[0] - self.old_position[0] ) == 2):
                if( self.new_position[0] > self.old_position[0] ):
                    self.notation = "0-0" # castle to the right, also referred to as "short castle"
                elif( self.new_position[0] < self.old_position[0] ):
                    self.notation = "0-0-0" # castle to the left, also referred to as "long castle"
                else:
                    raise Exception("invalid")

            return self.notation

        name : str
        color : bool # true means white moved, False is used for black
        position : tuple
        new_position : tuple
        check : bool
        capture : bool
        mate : bool
        notation : str
        en_passant : bool
        castle : bool
        current_board_position : dict


    @staticmethod
    def setup(starting_positon : dict) -> None:
        GameNotation.starting_position = starting_positon

    @staticmethod
    def register_move(piece : 'Piece', old_position : tuple[int,int], new_position : tuple[int,int], capture : bool, check : bool, mate : bool, en_passant : bool, castle : bool) -> None:
        # in case a 'new' move is played while a reverted board is shown, the moves after the curent one need to be deleted since
        if( GameNotation.active_position_index != 0 ):
            # abs GameNotation.active_position_index denotes how many many moves have been reverted
            for i in range( abs(GameNotation.active_position_index) ):
                del GameNotation.moves[-1]
            GameNotation.active_position_index = 0

        GameNotation.moves.append( GameNotation.Move( piece.name, piece.white, old_position, new_position, capture, check, mate, en_passant, castle ) )

    @staticmethod
    def notation_to_numbers(position : str) -> tuple[int, int] | None:
        if( len(position) != 2 ):  # chess position consists of a letter, whose position in the alphabet marks the column,, and a row
            return None

        columns = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:Config.chess_board_fields_per_axis]
        try:  # this program starts in the upper left corner with 1,1; this 'flips' the row;
            ret = (  columns.index( position[0] ) + 1, int(position[1]) * -1 + Config.chess_board_fields_per_axis + 1  )
        except Exception as e: # this triggers when the first element of position isn't a letter
            print(e)
            return None

        return ret

    @staticmethod
    def number_to_notation(position : tuple[int,int]) -> str:
        ret = str("ABCDEFGHIJKLMNOPQRSTUVWXYZ")[position[0]-1]
        ret += str( 1 - position[1] + Config.chess_board_fields_per_axis) # this inverts the row
        return ret

    @staticmethod
    def get_last_move():
        if( len(GameNotation.moves) > 0 ):
            return GameNotation.moves[-1]
        return None

    @staticmethod
    def revert_move(callback, sender) -> None:  # unused arguments required by dpg
        # checking if any move, which could be reverted, has been played
        if( len(GameNotation.moves) < 1 ):
            return

        # checking whether the user is tryinng to revert to a state before the first move
        if( abs(GameNotation.active_position_index-1) > len(GameNotation.moves) ):
            return
        GameNotation.active_position_index -= 1

        move = GameNotation.moves[GameNotation.active_position_index]

        if(move.castle == False and (move.capture == False or move.en_passant == True) and False):
            piece = Board.chess_piece_on_square( position=move.new_position, white=move.color )
            Board.render_allowed_moves(piece=0, delete_old=True, render_new=False)
            Board.pieces[piece].move( new_position=move.old_position, register_move=False )

        # spawns in a new pawn
        if( move.en_passant == True and False):
            pos = (move.new_position[0], move.old_position[1])
            Board.pieces.append( Piece(parent=Board.pieces_layer_tag, name="pawn", position= pos , white=not Board.pieces[piece].white) )                
            Board.pieces[-1].render(offset=Board.current_board_coordinates[0], dimension=Board.current_board_coordinates[1][0]-Board.current_board_coordinates[0][0])

        if( (move.capture == True and move.en_passant == False) or move.castle == True or True ):

            current_position = copy.deepcopy(move.current_board_position)
            target_position = copy.deepcopy(GameNotation.moves[ GameNotation.active_position_index - 1 ].current_board_position)

            white = True
            for color in ["black","white"]:
                white = not white

                # target position for a color
                target_pos_color = target_position[color]
                current_pos_color = current_position[color]
                
                for piece_name in target_pos_color:
                    # removing common elements; list of positions of a single piece for a single color
                    current = list( set(current_pos_color[piece_name]) - set(target_pos_color[piece_name]) )
                    target = list( set(target_pos_color[piece_name]) - set(current_pos_color[piece_name]) )
                    
                    # spawning in previously (in the move reverted from) captured pieces
                    for k in target:
                        Board.pieces.append( Piece(name=piece_name, white=white, position=GameNotation.notation_to_numbers(k), parent=Board.pieces_layer_tag) )
                        Board.pieces[-1].render( offset=Board.current_board_coordinates[0], dimension=Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0] )

                    # capturing pieces
                    for l in current:
                        buffer = Board.chess_piece_on_square(  position=GameNotation.notation_to_numbers(l), white=white )
                        Board.pieces[buffer].render( delete_old=True, render_new=False )
                        Board.pieces.remove( Board.pieces[buffer] )
                        


        Board.active_color = move.color

    @staticmethod
    def advance_move(callback, sender) -> None:  # unused arguments required by dpg
        if( GameNotation.active_position_index == 0 ):
            return

        if( len(GameNotation.moves) < 0 ):
            return

        move = GameNotation.moves[ GameNotation.active_position_index ]
        piece = Board.chess_piece_on_square( position=move.old_position, white=move.color )
        Board.render_allowed_moves(piece=0, render_new=False, delete_old=True)
        Board.pieces[piece].move( new_position=move.new_position, register_move=False )
        Board.active_color = not move.color
        GameNotation.active_position_index += 1

    @staticmethod
    def clear() -> None:
        #GameNotation.starting_position.clear()
        GameNotation.moves.clear()
        GameNotation.active_position_index = 0

    @staticmethod
    def save_game(filename : str) -> None:
        try:
            file = open( os.path.join(Config.default_saving_folder, filename), 'w' )
        except:
            return

        gamehistory : list[dict] = []
        for i in GameNotation.moves:
            buffer = {"name" : i.name,
                      "color" : i.color,
                      "capture" : i.capture,
                      "check" : i.check,
                      "mate" : i.mate,
                      "castle" : i.castle,
                      "en_passant" : i.en_passant,
                      "old_position" : list(i.old_position),
                      "new_position" : list(i.new_position),
                      "current_board_position" : i.current_board_position}
            gamehistory.append(buffer)

        data = {"starting_position" : GameNotation.starting_position,
                "active_color" : list(["black","white"]) [int(Board.active_color)],
                "game_history" : gamehistory}

        json.dump(data, file)
        file.close()

    @staticmethod
    def load_game(filename : str) -> None:
        try:
            file = open( os.path.join(Config.default_saving_folder, filename), 'r' )
            data = json.load(file)
        except:
            return

        GameNotation.clear()
        Board.clear(clear_chess_board=False)
        
        colors = ["black", "white"]
        Board.active_color = bool( colors.index(data["active_color"]) )
        GameNotation.starting_position = data["starting_position"]

        buffer = data["game_history"]

        for i in buffer:
            app = GameNotation.Move( name=i["name"], color=i["color"], position=i["old_position"], new_position=i["new_position"],
                 check=i["check"], en_passant=i["en_passant"], capture=i["capture"], mate=i["mate"], castle=i["castle"], create_position=False )
            app.current_board_position = i["current_board_position"]
            GameNotation.moves.append( app )
            #GameNotation.moves[-1].current_board_position=i["current_board_position"]

        GameNotation.active_position_index = 0

        if( len(GameNotation.moves) == 0 ):
            return

        current_move = GameNotation.moves[-1].current_board_position
        Board.captured_pieces.clear()
        for i in Board.pieces:
            i.render(render_new=False, delete_old=True)
        Board.pieces.clear()

        for piece_name in current_move[ colors[0] ]:
            for position in current_move[ colors[0] ][piece_name]:
                Board.pieces.append( Piece(name=piece_name, white=False, parent=Board.pieces_layer_tag, position=GameNotation.notation_to_numbers(position)) )
        for piece_name in current_move[ colors[1] ]:
            for position in current_move[ colors[1] ][piece_name]:
                Board.pieces.append( Piece(name=piece_name, white=True, parent=Board.pieces_layer_tag, position=GameNotation.notation_to_numbers(position)) )

        Board.render_pieces(offset=Board.current_board_coordinates[0], width=Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0],
            height=Board.current_board_coordinates[1][1] - Board.current_board_coordinates[0][1])


    starting_position : dict = {}
    moves : list[Move] = []
    active_position_index : int = 0  # saves the index of the currently used position in 'moves' (variable); normally this viariably is 0; 
                                     #in the case of reverted move(s), this flag indicates to the reversion to not be attached to the moves list


class Board:
    @staticmethod
    def setup(parent) -> None:

        with dpg.child_window(tag=Board.child_window_tag, parent=parent, no_scrollbar=True, no_scroll_with_mouse=True):
            with dpg.drawlist(tag=Board.draw_list_tag, width=100, height=100):  # draw list so boundaries are created for the drawing&rendering
                with dpg.draw_layer(tag=Board.board_layer_tag):
                    pass
                with dpg.draw_layer(tag=Board.pieces_layer_tag):
                    pass
                with dpg.draw_layer(tag=Board.allowed_move_layer_tag):
                    pass
            pass


    @staticmethod
    def setup_pieces() -> None:
        try:
            for element in Config.default_setup["white"]:
                for i in Config.default_setup["white"][element]:
                    Board.pieces.append( Piece(name=element, position=GameNotation.notation_to_numbers(i), white=True, parent=Board.pieces_layer_tag ) )


            for element in Config.default_setup["black"]:
                for i in Config.default_setup["black"][element]:
                    Board.pieces.append(Piece(name=element, position=GameNotation.notation_to_numbers(i), white=False, parent=Board.pieces_layer_tag))
        except Exception as e:
            print(e)

        Board.render_pieces(offset=Board.current_board_coordinates[0], width=Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0],
                                 height=Board.current_board_coordinates[1][1] - Board.current_board_coordinates[0][1])

    @staticmethod
    def clear(clear_chess_board : bool = True, clear_pieces : bool = True, clear_allowed_moves : bool = True) -> None:
        if( clear_allowed_moves ):
            Board.render_allowed_moves(piece=0, delete_old=True, render_new=False)

        if( clear_pieces ):
            for i in Board.pieces:
                i.render(delete_old=True, render_new=False)
            Board.pieces = []

        if( clear_chess_board ):
            for i in Board.board_rectangles:
                if(dpg.does_item_exist(i)):
                    dpg.delete_item(i)
            Board.board_rectangles.clear()

    @staticmethod
    def legal_position(position : tuple[int, int]) -> bool:
        return ( position[0] > 0  and  position[1] > 0  and  position[0] <= Config.chess_board_fields_per_axis  and  position[1] <= Config.chess_board_fields_per_axis)

    @staticmethod
    def chess_piece_on_square( position = (0,0), white : bool | None = None, pieces_list : list | None = None) -> int | None: # if white is None, the func will check if any piece is on that square
        if( pieces_list is None ): # if there is no list of pieces specified the default list will be used
            pieces_list = Board.pieces

        if( white is None):
            for i in range(len(pieces_list)):
                if( position == (pieces_list[i].column, pieces_list[i].row)  ):
                    return i
        else:
            for i in range(len(pieces_list)):
                if( position == (pieces_list[i].column, pieces_list[i].row) and pieces_list[i].white == white ):
                    return i
        return None

    @staticmethod
    def get_king_position(color : bool, pieces_list : list | None = None) -> tuple[int, int] | None:
        if(pieces_list == None):
            pieces_list = Board.pieces

        for i in pieces_list:
            if( i.name == "king" and i.white == color ):
                return (i.column, i.row)
        return None

    @staticmethod
    def check_for_checks(king_color : bool, pieces_list : list | None = None) -> bool:
        if(pieces_list == None):
            pieces_list = Board.pieces
        king_position = Board.get_king_position(king_color)
        for i in pieces_list:
            if(i.white != king_color and i.name != "king"):
                if( king_position in i.get_unchecked_moves(pieces_list=pieces_list) ):
                    return True
        return False

    @staticmethod
    def check_for_legal_moves( color : bool, pieces_list : list | None = None ) -> bool:
        if(pieces_list is None):
            pieces_list = Board.pieces

        moves = []
        for i in pieces_list:
            if( i.white == color ):
                moves.extend( i.get_moves(pieces_list=pieces_list) )

        # if there are no legal moves for a color and the king is in check
        return len(moves) != 0

    @staticmethod
    def is_move_legal( playing_party : bool, piece : int, new_position : tuple[int,int] ) -> bool:
        legal = True
        new_pieces = copy.deepcopy(Board.pieces)

        new_pieces[piece].column = new_position[0]
        new_pieces[piece].row = new_position[1]

        # capturing piece should there be one on the new position
        if( Board.chess_piece_on_square( position=new_position, white=not playing_party, pieces_list=new_pieces) != None ):
            new_pieces.remove(   new_pieces[  Board.chess_piece_on_square( position=new_position, white=not playing_party, pieces_list=new_pieces)  ]   )

        king_position = Board.get_king_position(playing_party, new_pieces)

        for i in new_pieces:
            if( i.white != playing_party):
                if( king_position in i.get_unchecked_moves(pieces_list=new_pieces) ):
                    legal = False

        return legal

    @staticmethod
    def move_handler(column, row) -> None:
        # column and row define the coordinates(chess field) which has been clicked
        if(Board.active_piece == -1):
            buffer = Board.chess_piece_on_square(position=(column, row), white=Board.active_color)
            if(buffer != None):
                Board.active_piece = buffer

        if(Board.allowed_moves_shown == True):
            # moving the actual piece
            if( (column,row) in Board.allowed_moves.keys() and Board.active_piece != -1 ):
                Board.pieces[Board.active_piece].render( offset = Board.current_board_coordinates[0], dimension = Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0], render_new=True, delete_old=True )
                Board.pieces[Board.active_piece].move( (column, row) )
                Board.render_allowed_moves(Board.active_piece, delete_old=True, render_new=False)

                Board.active_color = not Board.active_color
                Board.active_piece = -1

            # the active piece has been clicked; no action required
            elif( Board.chess_piece_on_square( position=(column, row), white=Board.active_color ) == Board.active_piece ):
                pass

            # changing active piece
            elif( not (column,row) in Board.allowed_moves.keys() and Board.active_piece != -1 and Board.chess_piece_on_square( position=(column, row), white=Board.active_color ) != Board.active_piece
             and Board.chess_piece_on_square( position=(column, row), white=Board.active_color ) != None):
                Board.active_piece = Board.chess_piece_on_square( position=(column, row), white=Board.active_color )
                Board.render_allowed_moves(piece=Board.active_piece, delete_old=True, render_new=True )

            # hiding moves
            else:
                Board.active_piece = -1
                Board.render_allowed_moves(piece=Board.active_piece, delete_old=True, render_new=False) ### fun fact: when I was trying to add the logic to switch the active piece while the allowed moves were shown this line was

        # if there is an active peace but no moves shown, it means that a piece was just marked active at the top of this function
        else:
            if(Board.active_piece != -1):
                Board.render_allowed_moves(piece=Board.active_piece, delete_old=True, render_new=True )

    @staticmethod
    def render_board(offset=(0, 0), dimension=100) -> None:  # offset defines the offset from (0,0) in the child window, dimension the size of the chess board
        x, y = offset
        field_size = dimension / Config.chess_board_fields_per_axis  # for convenience

        Board.board_rectangles.append(dpg.generate_uuid())
        # this covers up the area of the previous board; 1px margin is required so no lines show up when shrinking the window
        dpg.draw_rectangle(pmin=(Board.current_board_coordinates[0][0] - 1, Board.current_board_coordinates[0][1] - 1),
                           pmax=(Board.current_board_coordinates[1][0] + 1, Board.current_board_coordinates[1][1] + 1),
                           fill=Config.chess_board_background_colour, color=Config.chess_board_background_colour,
                           parent=Board.board_layer_tag, tag=Board.board_rectangles[-1])

        Board.board_rectangles.append(dpg.generate_uuid())
        # the rectangle covers the entire chess board in color1, so the for loop only has to render half the board in color2
        dpg.draw_rectangle(pmin=(x, y), pmax=(x + dimension, y + dimension), fill=Config.chess_board_color1,
                           color=Config.chess_board_color1, parent=Board.board_layer_tag, tag=Board.board_rectangles[-1])

        for i in range(Config.chess_board_fields_per_axis):
            for j in range(Config.chess_board_fields_per_axis):
                if ((i + j) % 2 == 1):  # this shifts the colors (rectangles in color2) by one chess field each row; this way the alternating pattern is created
                    Board.board_rectangles.append(dpg.generate_uuid())
                    dpg.draw_rectangle(pmin=(x + i * field_size, y + j * field_size),
                                       pmax=(x + (i + 1) * field_size, y + (j + 1) * field_size),
                                       fill=Config.chess_board_color2, color=Config.chess_board_color2,
                                       parent=Board.board_layer_tag, tag=Board.board_rectangles[-1])

    @staticmethod
    def render_pieces(offset = (0,0), width = 100, height = 100) -> None:
        for piece in Board.pieces:
            piece.render(offset=offset, dimension=min(width, height))


    @staticmethod
    def render_allowed_moves(piece, delete_old=True, render_new=True) -> None:
        if (delete_old):
            for item in Board.allowed_moves.values():
                if (dpg.does_item_exist(item)):
                    dpg.delete_item(item)
                else:
                    print("item does not exist")
            Board.allowed_moves = {}  # resetting the dict
            Board.allowed_moves_shown = False
            Board.active_piece = -1

        if (render_new):
            Board.active_piece = piece
            dimension = Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0]
            field_size = dimension / Config.chess_board_fields_per_axis
            try:
                for column, row in Board.pieces[piece].get_moves():
                    if( not (column,row) in Board.allowed_moves.keys()):
                        Board.allowed_moves[(column, row)] = dpg.generate_uuid()

                        # column-1 is required because internal coords start at (1,1) and need to be shifted to start at (0,0); Board.current...[0][0] is the offset
                        dpg.draw_circle(
                            center=(field_size * (column - 1) + (field_size / 2) + Board.current_board_coordinates[0][0],
                                    field_size * (row - 1) + (field_size / 2) + Board.current_board_coordinates[0][1]),
                            radius=field_size / 6, color=Config.allowed_moves_indicator_color, thickness=5,
                            parent=Board.allowed_move_layer_tag, tag=Board.allowed_moves[(column, row)]
                        )

                Board.allowed_moves_shown = True
            except Exception as e:
                print(e)

    @staticmethod
    def render(width, height) -> None:  # call the functions which render each individual layer
        # this is the margin required so everything is displayed within view in the child window/draw list
        height -= Config.child_window_spacer
        width -= Config.child_window_spacer
        offset = ((max(width, height) - height) / 2, (max(width, height) - width) / 2)

        Board.render_board(offset=offset, dimension=min(width, height))
        Board.render_pieces(offset=offset, width=width, height=height)
        if( Board.active_piece != -1):
            Board.render_allowed_moves(piece=Board.active_piece,delete_old=True,render_new=True)

        Board.current_board_coordinates = [offset]
        Board.current_board_coordinates.append((width - Board.current_board_coordinates[0][0], height - Board.current_board_coordinates[0][1]))
        # inverting the pmin/offset coords to pmax/bottom right coords

    @staticmethod
    def resize(pos=(0, 0), width=100, height=100) -> None:  # pos is the offset from (0,0) of the window
        dpg.configure_item(item=Board.child_window_tag, pos=pos, width=width, height=height)
        dpg.configure_item(item=Board.draw_list_tag, pos=pos, width=width, height=height)

        # dpg.draw_rectangle(pmin=(0,0), pmax=(width-100, height), fill=Config.chess_board_color2, parent=Board.board_layer_tag)
        # dpg.draw_rectangle(pmin=(0,0),pmax=(width,height), fill=Config.chess_board_background_colour,color=Config.chess_board_background_colour,parent=Board.board_layer_tag)
        Board.render(width, height)

    @staticmethod
    def click_handler(x: int, y: int) -> None:
        x -= Config.child_window_pixel_offset
        y -= Config.child_window_pixel_offset

        # checking if click is on the chess board
        if (x >= Board.current_board_coordinates[0][0] and y >= Board.current_board_coordinates[0][1] and x <=
                Board.current_board_coordinates[1][0] and y <= Board.current_board_coordinates[1][1]):
            field_size = Board.current_board_coordinates[1][0] - Board.current_board_coordinates[0][0]
            # in px; for convenience and more readability

            # x - Board.current_..... gets the x coordinate relative to the board; dividing by the field_size gives a relative coordinate from 0(left edge) to 1(right edge)
            # multiplying with the amount of playing fields extrapolates these coords from 0 to <amount of board fields>; casting to an int removes the decimal places leaving just the coords
            # coordinates start at 0; +1 converts them into 'normal' format
            column = int((x - Board.current_board_coordinates[0][0]) / field_size * Config.chess_board_fields_per_axis) + 1
            row = int((y - Board.current_board_coordinates[0][1]) / field_size * Config.chess_board_fields_per_axis) + 1

            Board.move_handler(column, row)

        pass

    pieces: list[Piece] = []
    captured_pieces : list[Piece] = []
    allowed_moves = {}  # used to saves the gray dots which mark fields with legal moves; key is a tuple of coordinates, value the dpg tag
    allowed_moves_shown = False
    active_piece = -1 # index to list which piece is currently selected to move; -1 means that there is no active peace
    active_color = True    # True means white; False Black
    current_board_coordinates = [(0, 0), (0, 0)]  # saves the current top left and lower right corners

    draw_list_tag = dpg.generate_uuid()
    board_layer_tag = dpg.generate_uuid()
    allowed_move_layer_tag = dpg.generate_uuid()
    pieces_layer_tag = dpg.generate_uuid()
    child_window_tag = dpg.generate_uuid()
    board_rectangles = []


class EndOfGame:
    @staticmethod
    def setup(parent : int):
        EndOfGame.parent_tag = parent
        with dpg.popup(parent, modal=True, tag=EndOfGame.main_tag):
            pass

    @staticmethod
    def show(message : str, width : int = 300, height : int = 180):
        for i in EndOfGame.sub_tags:
            if( dpg.does_item_exist(i) ):
                dpg.delete_item(i)
        EndOfGame.sub_tags.clear()

        EndOfGame.sub_tags.append( dpg.generate_uuid() )
        EndOfGame.sub_tags.append( dpg.generate_uuid() )
        EndOfGame.sub_tags.append( dpg.generate_uuid() )
        EndOfGame.sub_tags.append( dpg.generate_uuid() )
        dpg.add_text(message, parent=EndOfGame.main_tag, tag=EndOfGame.sub_tags[-1])
        with dpg.group(horizontal=True, parent=EndOfGame.main_tag, tag=EndOfGame.sub_tags[-2]):
            dpg.add_button(label="New Game", tag=EndOfGame.sub_tags[-3], callback=EndOfGame.new_game_callback)
            dpg.add_button(label="Save Game", tag=EndOfGame.sub_tags[-4], callback=EndOfGame.save_game_callback)

        dpg.configure_item(item=EndOfGame.main_tag, show=True, min_size=(width,height) )
        EndOfGame.active = True

    @staticmethod
    def new_game_callback(callback, sender):
        dpg.configure_item(item=EndOfGame.main_tag, show=False)
        Menu.start_game_button_click(0,0)

    @staticmethod
    def save_game_callback(callback, sender):
        filename = "test.json"
        GameNotation.save_game( filename )
        dpg.configure_item(item=EndOfGame.main_tag, show=False)

    active : bool = False
    main_tag : int = dpg.generate_uuid()
    sub_tags = []
    parent_tag : int


# used as window part responsible for actions such as starting a new game
class Menu:
    @staticmethod
    def setup(parent_tag : int):
        Menu.parent_tag = parent_tag
        with dpg.child_window(parent=parent_tag, tag=Menu.window_tag, label="Menu"):
            with dpg.group(horizontal=True, tag=Menu.game_options_group):
                dpg.add_button(tag=Menu.start_game_button_tag, label="Start Game", callback=Menu.start_game_button_click)
                dpg.add_button(tag=Menu.stop_game_button_tag, label="Stop Game", enabled=False, callback=Menu.stop_game_button_click)
            with dpg.group(horizontal=True, tag=Menu.revert_advance_move_group):
                dpg.add_button(tag=Menu.revert_button_tag, label="Revert Move", callback=GameNotation.revert_move)
                dpg.add_button(tag=Menu.advance_button_tag, label="Redo Move", callback=GameNotation.advance_move)
            with dpg.group(horizontal=True, tag=Menu.save_load_group_tag):
                dpg.add_button(tag=Menu.save_button_tag, label="Save Game", callback=Menu.save_game_button_click)
                dpg.add_button(tag=Menu.load_button_tag, label="Load Game", callback=Menu.load_game_button_click)
            dpg.add_text(label="", show=False, tag=Menu.poup_parent_tag)
            pass
    @staticmethod
    def resize(pos : tuple[int,int], width : int, height : int) -> None:
        dpg.configure_item(item=Menu.window_tag, pos=pos, width=width, height=height)

    @staticmethod
    def start_game_button_click(callback, sender) -> None:  # unused arguments required by dpg
        dpg.configure_item(item=Menu.start_game_button_tag, label="New Game")
        dpg.configure_item(item=Menu.stop_game_button_tag, enabled=True)
        GameNotation.clear()
        Board.clear(clear_chess_board=False, clear_pieces=True, clear_allowed_moves=True)
        Board.setup_pieces()
        Board.active_color = True

    @staticmethod
    def stop_game_button_click(callback, sender):
        Board.clear(False, True, True)
        GameNotation.clear()
        dpg.configure_item(item=Menu.stop_game_button_tag, enabled=False)

    @staticmethod
    def save_game_button_click(callback, sender):
        filename = "test.json"
        GameNotation.save_game(filename)

    @staticmethod
    def load_game_button_click(callback, sender):
        filename = "test.json"
        GameNotation.load_game(filename)


    parent_tag : int
    window_tag : int = dpg.generate_uuid()
    game_options_group : int = dpg.generate_uuid()
    start_game_button_tag : int = dpg.generate_uuid()
    stop_game_button_tag : int = dpg.generate_uuid()

    revert_advance_move_group : int = dpg.generate_uuid()
    revert_button_tag : int = dpg.generate_uuid()
    advance_button_tag : int = dpg.generate_uuid()
    poup_parent_tag : int = dpg.generate_uuid()
        
    save_load_group_tag : int = dpg.generate_uuid()
    save_button_tag : int = dpg.generate_uuid()
    load_button_tag : int = dpg.generate_uuid()


def placeholder() -> None:  # used to define variables in Element as function pointers
    pass

# holds information about a specific vertical element in 'Window'
class Element:
    tag: int | None
    resize_function = placeholder
    relative_size: float = 0
    current_coordinates = [(0, 0), (0, 0)]
    click_handler = placeholder

    def __init__(self, tag: int | None = 0, resize_function = None, relative_size : float = 0, current_coordinates : list[tuple[int,int]] = [(0, 0), (0, 0)], click_handler = None):
        self.tag = tag
        self.resize_function = resize_function
        self.relative_size = relative_size
        self.current_coordinates = current_coordinates
        self.click_handler = click_handler


class Window:
    @staticmethod
    def setup() -> None:
        with dpg.window(tag=Window.primary_window_tag):
            pass
        dpg.set_primary_window(window=Window.primary_window_tag, value=True)

        Menu.setup(Window.primary_window_tag)
        Board.setup(Window.primary_window_tag)

        with dpg.handler_registry(tag=Window.global_handler_registry_tag):
            dpg.add_mouse_click_handler(callback=Window.mouse_click)

        with dpg.item_handler_registry(tag=Window.handler_registry_tag):
            dpg.add_item_resize_handler(callback=Window.resize)
        dpg.bind_item_handler_registry(Window.primary_window_tag, Window.handler_registry_tag)

    @staticmethod
    def mouse_click():
        x, y = dpg.get_mouse_pos(local=False)
        for element in Window.element_proportions:
            # checking whether the cursor is inside the current dpg-element
            if (x >= element.current_coordinates[0][0] and y >= element.current_coordinates[0][1] and x <=
                    element.current_coordinates[1][0] and y <= element.current_coordinates[1][1]):
                # print(f"Widget found {element.tag}")
                if (not element.click_handler is None):
                    # handing over the coordinates to the click_handler relative to its own widget
                    (element.click_handler)(x - element.current_coordinates[0][0],
                                            y - element.current_coordinates[0][1])

    @staticmethod
    def resize(width, height) -> None:  # unused parameters are required by the dpg resize_handler, which hands over wrong values
        Window.update_element_proportions_sum()
        # print(Window.element_proportion_sum)

        usable_width = dpg.get_item_width(item=Window.primary_window_tag) - Config.global_spacer * 2
        usable_height = dpg.get_item_height(item=Window.primary_window_tag) - Config.global_spacer * (
                    len(Window.element_proportions) + 1)
        # the global spacer will be used as separation between the singular items all well as at the bottom and top of the window

        position_y = Config.global_spacer  # Used as the running sum of the y-position
        for element in Window.element_proportions:
            height = usable_height * element.relative_size / Window.element_proportion_sum
            if (element.resize_function is None and element.tag != None):  # if there is a tag but no resize function, the dpg 'configure_item' function is used
                dpg.configure_item(item=element.tag, pos=(Config.global_spacer, position_y), width=usable_width, height=height)

            elif (element.resize_function != None):  # the function pointer from 'element' is called
                element.resize_function(pos=(Config.global_spacer, position_y), width=usable_width, height=height)

            else:
                raise Exception(f"No 'resize_function' defined for element {element.tag}")
            element.current_coordinates = [(Config.global_spacer, position_y), (Config.global_spacer + usable_width, position_y + height)]
            position_y += (height + Config.global_spacer)

    @staticmethod
    def update_element_proportions_sum() -> None:
        Window.element_proportion_sum = 0
        for i in Window.element_proportions:
            Window.element_proportion_sum += i.relative_size

    test_child_window = dpg.generate_uuid()
    handler_registry_tag = dpg.generate_uuid()
    global_handler_registry_tag = dpg.generate_uuid()

    primary_window_tag = dpg.generate_uuid()

    element_proportion_sum = 0
    element_proportions = [
        Element(tag=None, resize_function=Menu.resize, relative_size=4, current_coordinates=[(0,0),(0,0)], click_handler=None),
        Element(tag=None, resize_function=Board.resize, relative_size=8, current_coordinates=[(0,0),(0,0)], click_handler=Board.click_handler)
    ]


def main():
    Config.load("/home/conrad/Development/projects/pychess/config.json")
    Textures.load()

    Window.setup()
    PromotionPopup.setup(Menu.start_game_button_tag)
    GameNotation.setup(Config.default_setup)
    EndOfGame.setup(Menu.poup_parent_tag)

    dpg.create_viewport(title="Chess", large_icon=Config.large_icon, small_icon=Config.small_icon)
    dpg.show_viewport()
    dpg.setup_dearpygui()
    dpg.start_dearpygui()
    print( [f.notation for f in GameNotation.moves] )

main()

dpg.destroy_context()
