#!/usr/bin/python3

import dearpygui.dearpygui as dpg
from enum import Enum
import copy
import weakref
import logging
import string
import json
import os


dpg.create_context()


class Config:
    @staticmethod
    def load(_filename) -> None:
        try:
            Config.filename = _filename
            file = open(_filename, 'r')
            Config.data = json.load(file)
            file.close()

            for i in Config.data:
                if( not hasattr(Config, i) ):
                    try:
                        setattr(Config, i, Config.data[i])
                    except Exception as e:
                        logging.warning(f"failed to set 'Config' attribute '{i}': {e}")
                else:
                    logging.warning(f"name '{i}' already occupied")
        except Exception as e:
            logging.error(f"failure while loading '{_filename}': {e}")
            raise Exception(f"failure while loading '{_filename}': {e}")

    filename = ""
    data = {}


class Textures:
    @staticmethod
    def load() -> None:
        try:
            logging.log(logging.INFO, "loading textures...")
            texture_dictionary = os.listdir(Config.chess_pieces_folder)
            for i in texture_dictionary:
                try:
                    width, height, channels, data = dpg.load_image( os.path.join(Config.chess_pieces_folder, i) )
                    key = (width, height, i.rsplit('.',1)[0])
                    # in case multiple files share the same name before the file extension
                    if( Textures.does_texture_name_exist(i) == False ):
                        Textures.data[key] = dpg.generate_uuid()
                        #print(f"{key[2]}: '{Textures.data[key]}'")
                        with dpg.texture_registry():
                            dpg.add_static_texture(width, height, data, tag=Textures.data[key])
                    else:
                        logging.warning(f"texture '{key[2]}' already exists")
                except Exception as e:
                    logging.warning(f"failed to load texture from file '{i}': {e}")
        except Exception as e:
            logging.error(f"failure while parsing texture dictionary '{Config.chess_pieces_folder}': {e}")
            raise Exception(f"failure while parsing texture dictionary '{Config.chess_pieces_folder}': {e}")
        logging.log(logging.INFO, "textures loaded")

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


class Position:
    def __init__(self, value : list[int] | tuple[int,int] | str, check_validity : bool = True):
        if( type(value) == str ):
            self.from_str(value)
        elif( isinstance(value, (list,tuple)) ):
            self.file = value[0]
            self.rank = value[1]
        else:
            raise Exception(f"invalid parameter: {type(value)}")
        if( not self.legal() and check_validity ):
            raise Exception(f"position out of bounds")

        self.file = int( self.file )
        self.rank = int( self.rank )

    def tuple(self) -> tuple[int,int]:
        return (self.file, self.rank)

    def from_str(self, value : str) -> tuple:
        assert len(value) == 2
        self.file = str(string.ascii_uppercase).index(value[0].upper())
        self.rank = - int(value[1]) + Config.chess_board_fields_per_axis
        return (self.file, self.rank)

    def to_str(self) -> str:
        return str(string.ascii_uppercase)[self.file] + str( - self.rank + Config.chess_board_fields_per_axis )

    def __str__(self) -> str:
        return self.to_str()

    def legal(self) -> bool:
        return self.file >= 0 and self.rank >= 0 and self.file < Config.chess_board_fields_per_axis and self.rank < Config.chess_board_fields_per_axis

    def __add__(self, other : tuple) -> 'Position':
        return Position (( self.file + other[0], self.rank + other[1] ), False)

    def __eq__(self, other):
        return self.file == other.file and self.rank == other.rank

    def __hash__(self):
        return hash(self.file*Config.chess_board_fields_per_axis+self.rank)

    file : int  # denotes 'column'; usually named from 'a' (left side) to 'h' (right side). This program counts from 0 (left side) to 7 (right side)
    rank : int  # denotes 'row'; usually named from 1 (bottom) to 8 (top). Here they are named from 0 (top) to 7 (bottom)




class COLOR(Enum):
    BLACK = 0
    WHITE = 1

    @staticmethod
    def invert(color : 'COLOR'):
        if(color == COLOR.BLACK):
            return COLOR.WHITE
        elif(color == COLOR.WHITE):
            return COLOR.BLACK
        else:
            raise Exception(f"undefined color: '{color}'")


class PIECES(Enum):
    NONE = 0
    PAWN = 1
    KNIGHT = 2
    BISHOP = 3
    ROOK = 4
    QUEEN = 5
    KING = 6

    @staticmethod
    def get_name(input : str):
        if( hasattr(PIECES, input.upper()) ):
            return getattr(PIECES, input.upper())
        else:
            raise Exception(f"piece '{input}' cannot be found")




class GameLogic:

    class Piece:
        def __init__(self, color: 'COLOR', piece: 'PIECES'):
            self.color = color
            self.piece = piece


        def __eq__(self, other) -> bool:
            try:
                buffer = self.color == other.color and self.piece == other.piece
                return buffer
            except:
                raise Exception(f"invalid comparison beetween 'GameLogic.Piece' and {str(type(other))}")

        def __str__(self) -> str:
            return self.color.name + ' ' + self.piece.name

        def texture_tag(self) -> int:
            name = self.color.name.lower() + '-' + self.piece.name.lower()
            return Textures.get_texture_tag(name)

        color: 'COLOR'
        piece: 'PIECES'

    TEXTURES = {}


    class MoveGen:
        @staticmethod
        def init():
            GameLogic.MoveGen.PAWN_PROMOTION_ROWS = {COLOR.WHITE : 0, COLOR.BLACK : Config.chess_board_fields_per_axis-1}
            # -1 because the count starts at 0; another -1 because it's the second to last row
            GameLogic.MoveGen.PAWN_STARTING_ROWS = {COLOR.BLACK : 1, COLOR.WHITE : Config.chess_board_fields_per_axis-2}
            GameLogic.MoveGen.PAWN_MOVE_DIRECTION = {COLOR.WHITE : -1, COLOR.BLACK : 1}   
            
            GameLogic.MoveGen.MOVE_FUNCTIONS = {PIECES.PAWN : GameLogic.MoveGen.pawn_moves, PIECES.KING : GameLogic.MoveGen.king_moves,
                                                PIECES.KNIGHT : GameLogic.MoveGen.knight_moves, PIECES.BISHOP : GameLogic.MoveGen.bishop_moves,
                                                PIECES.ROOK : GameLogic.MoveGen.rook_moves, PIECES.QUEEN : GameLogic.MoveGen.queen_moves}


        @staticmethod
        def unchecked_moves(position : 'Position') -> list['Position']:
            piece = GameLogic.get_piece(position)
            return GameLogic.MoveGen.MOVE_FUNCTIONS[piece.piece](position, piece)

        @staticmethod
        def rook_moves(position : 'Position', piece : 'GameLogic.Piece'):
            directions : list[tuple] = [(1,0),(-1,0), (0,1),(0,-1)]
            moves : list['Move'] = []
            for i in directions:
                moves.extend( GameLogic.MoveGen.directional_moves(piece, position, i) )
            return moves

        @staticmethod
        def bishop_moves(position : 'Position', piece : 'GameLogic.Piece'):
            directions : list[tuple] = [(1,1),(-1,1), (-1,-1),(1,-1)]
            moves : list['Move'] = []
            for i in directions:
                moves.extend( GameLogic.MoveGen.directional_moves(piece, position, i) )
            return moves

        @staticmethod
        def queen_moves(position : 'Position', piece : 'GameLogic.Piece'):
            directions : list[tuple] = [(1,0),(-1,0), (0,1),(0,-1), (1,1),(-1,1), (-1,-1),(1,-1)]
            moves : list['Move'] = []
            for i in directions:
                moves.extend( GameLogic.MoveGen.directional_moves(piece, position, i) )
            return moves

        @staticmethod
        def pawn_moves(position : 'Position', piece : 'GameLogic.Piece') -> list['Move']:
            moves : list['Move'] = []

            # moving 1 square forward
            checking_position = position + (0,GameLogic.MoveGen.PAWN_MOVE_DIRECTION[piece.color])
            if( checking_position.legal() ):
                
                if(  GameLogic.square_occupied( checking_position )  ==  False  ):
                    moves.append( Move(piece=piece, old_position=position, new_position=checking_position, additional_data={}) )

                    # only if moving 1 sqaure forward is allwoed it is worth checking for two steps forward
                    # if this move were to block a check: this function generates moves that ignore checks and threats on the king
                    checking_position = position + ( 0, GameLogic.MoveGen.PAWN_MOVE_DIRECTION[piece.color]*2 )
                    if( checking_position.legal() ):
                        if(  position.rank == GameLogic.MoveGen.PAWN_STARTING_ROWS[piece.color]  and  GameLogic.square_occupied( checking_position )  == False  ):
                            moves.append(  Move(piece=piece, old_position=position, new_position=checking_position)  )

            # capture to the front right
            checking_position = position + (1, GameLogic.MoveGen.PAWN_MOVE_DIRECTION[piece.color])
            if( checking_position.legal() ):
                if( GameLogic.color_on_square( checking_position, COLOR.invert(piece.color) ) ):
                    metadata = {Move.SIGNALS.CAPTURED_PIECE : GameLogic.get_piece(checking_position)}
                    moves.append(  Move(piece=piece, old_position=position, new_position=checking_position, additional_data=metadata)  )

            # capture to the front left
            checking_position = position + (-1, GameLogic.MoveGen.PAWN_MOVE_DIRECTION[piece.color])
            if( checking_position.legal() ):
                if( GameLogic.color_on_square( checking_position, COLOR.invert(piece.color) ) ):
                    metadata = {Move.SIGNALS.CAPTURED_PIECE : GameLogic.get_piece(checking_position)}
                    moves.append(  Move(piece=piece, old_position=position, new_position=checking_position, additional_data=metadata)  )


            return moves


        @staticmethod
        def knight_moves(position : 'Position',piece : 'GameLogic.Piece') -> list['Move']:
            possiblities = [(-2,-1),(-2,1),(2,-1),(2,1),  (-1,-2),(-1,2),(1,-2),(1,2)]
            moves = []
            for i in possiblities:
                buffer = position + i
                if(buffer.legal()):
                    if( GameLogic.color_on_square(buffer, piece.color) == False ):
                        metadata = {}
                        if( GameLogic.color_on_square(buffer, COLOR.invert(piece.color)) ):
                            metadata = {Move.SIGNALS.CAPTURED_PIECE : GameLogic.get_piece(buffer)}
                        moves.append(  Move(piece=piece, old_position=position, new_position=buffer, additional_data=metadata)  )

            return moves


        @staticmethod
        def king_moves(position : 'Position', piece : 'GameLogic.Piece') -> list['Position']:
            possiblities = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
            moves = []
            for i in possiblities:
                buffer = position + i
                if( buffer.legal ):
                    if( GameLogic.square_occupied(buffer) == False ):
                        moves.append(  Move(piece=piece, old_position=position, new_position=buffer)  )
            return moves

        @staticmethod
        def directional_moves(piece : 'GameLogic.Piece', position : 'Position', direction : tuple[int,int]):
            running_position = position + direction
            moves : list['Move'] = []
            while( running_position.legal() ):

                # a piece cannot jump across a piece of the same color
                if( GameLogic.color_on_square(running_position, piece.color) ):
                    break

                metadata = {}
                # a piece of the opposite color can be captured
                if( GameLogic.color_on_square(running_position, COLOR.invert(piece.color)) ):
                    metadata[Move.SIGNALS.CAPTURED_PIECE] = GameLogic.get_piece(running_position)

                moves.append(  Move(piece=piece, old_position=position, new_position=running_position, notation_hints=[], additional_data=metadata)  )

                if( GameLogic.square_occupied(running_position) ):
                    break

                running_position = running_position + direction

            return moves

        PAWN_PROMOTION_ROWS : dict
        PAWN_MOVE_DIRECTION : dict
        PAWN_STARTING_ROWS : dict
        MOVE_FUNCTIONS : dict
        # MoveGen

    @staticmethod
    def init():
        GameLogic.MoveGen.init()
        # creating board
        try:
            GameLogic.board.clear()
        except:
            GameLogic.board = []
        buffer = [None] * Config.chess_board_fields_per_axis
        for i in range(Config.chess_board_fields_per_axis):
            GameLogic.board.append( copy.deepcopy(buffer) )


    @staticmethod
    def move(old_position : 'Position', new_position : 'Position', allow_captures : bool = False) -> None:
        assert old_position.legal() and new_position.legal()
        piece = GameLogic.get_piece(old_position)
        if( piece is None ):
            raise Exception(f"no piece to be moved from {old_position.to_str()}")

        if( GameLogic.square_occupied(new_position) and allow_captures == False ):
            raise Exception(f"piece would need to be captured")

        if( GameLogic.square_occupied(new_position) ):
            GameLogic.capture(new_position)

        GameLogic.board[new_position.file][new_position.rank] = piece
        GameLogic.board[old_position.file][old_position.rank] = None


    @staticmethod
    def capture(position : 'Position') -> None:
        assert position.legal()
        piece = GameLogic.get_piece(position)
        if( piece is None ):
            raise Exception(f"square {position.to_str()} is empty")
        GameLogic.board[position.file][position.rank] = None


    @staticmethod
    def spawn_piece(name : 'PIECES', color : 'COLOR', position : 'Position') -> None:
        assert position.legal()
        if( GameLogic.square_occupied(position) ):
            logging.warning(f"failed to spawn in {color.name} {name.name} on '{position.to_str}'")
            raise Exception(f"square '{position.to_str()}' occupied")

        piece = GameLogic.Piece(color, name)
        GameLogic.board[position.file][position.rank] = piece


    @staticmethod
    def promote_piece(position : 'Position', piece : 'GameLogic.Piece'):
        assert position.legal()
        if( not GameLogic.square_occupied(position) ):
            raise Exception(f"promotion attempt at '{position.to_str()}' failed")

        if( GameLogic.get_piece(position) == piece ):
            logging.warning(f"Promotion attempt on '{position.to_str()}': Cannot promote piece to itself")

        GameLogic.board[position.file][position.rank] = piece


    @staticmethod
    def color_on_square(position : 'Position', color : 'COLOR') -> bool:
        assert position.legal()
        buffer = GameLogic.board[position.file][position.rank]
        if( buffer is None ):
            return False
        elif( isinstance(buffer, GameLogic.Piece) ):
            return buffer.color == color
        # this should not trigger
        else:
            raise Exception(f"undefined element on sqaure {position}")


    @staticmethod
    def square_occupied(position : 'Position') -> bool:
        assert position.legal()
        return not GameLogic.board[position.file][position.rank] is None


    @staticmethod
    def get_piece(position : 'Position'):
        assert position.legal()
        return GameLogic.board[position.file][position.rank]

    @staticmethod
    def visualise():
        ret = ' ' * (len(GameLogic.board)*2 + 1)
        ret += '\n'
        for i in GameLogic.board:
            ret += ' '
            for j in i:
                try:
                    ret += j.piece.name[0].upper()
                except:
                    ret += '×'
                ret += ' '
            ret += '\n'
        return ret


    board : list[list]


class Move:
    # constants used for signaling in Move.metadata
    class SIGNALS(Enum):
        PROMOTION = 0
        CAPTURED_PIECE = 1
        CAPTURED_POSITION = 2
        SPAWN_PIECE = 3
        SPAWN_POSITION = 4
        ADDITIONAL_MOVE = 5


    def __init__(self, piece : 'GameLogic.Piece', old_position : 'Position', new_position : 'Position', notation_hints : list[str] = [],
                  additional_data : dict = {}, inverted : bool = False):
        self.piece = piece
        self.old_position = old_position
        self.new_position = new_position
        self.metadata = additional_data
        self.is_move_inverted = inverted
        if( not self.is_move_inverted ):
            self.generate_notation(notation_hints)

    def generate_notation(self, notation_hints : list[str]) -> str:
        self.notation = "".join(notation_hints)
        self.notation += self.piece.piece.name[0].upper()
        self.notation += self.new_position.to_str()
        return self.notation 

    def invert(self) -> 'Move':
        ret = Move(piece=self.piece, old_position=self.new_position, new_position=self.old_position)
        ret.is_move_inverted = not self.is_move_inverted
        ### funny bug when this line is removed
        ret.metadata.clear()

        # if there was a promotion, this swaps the original piece with the piece promoted to
        if( Move.SIGNALS.PROMOTION in self.metadata.keys() ):
            ret.piece = self.metadata[Move.SIGNALS.PROMOTION]
            ret.metadata[Move.SIGNALS.PROMOTION] = self.piece

        # this will spawn in a new piece
        if( Move.SIGNALS.CAPTURED_PIECE in self.metadata.keys()  ):
            ret.metadata[Move.SIGNALS.SPAWN_PIECE] = self.metadata[Move.SIGNALS.CAPTURED_PIECE]

        # if a position is specified the default position will be overwritten
        if( Move.SIGNALS.CAPTURED_POSITION in self.metadata ):
            ret.metadata[Move.SIGNALS.SPAWN_POSITION] = self.metadata[Move.SIGNALS.CAPTURED_POSITION]
            
        # default spawn position for a piece is the old position of the piece 'self.piece'
        if( Move.SIGNALS.SPAWN_PIECE in self.metadata.keys() ):
            print(f"piece spawn added: {self.metadata[Move.SIGNALS.SPAWN_PIECE]}")
            ret.metadata[Move.SIGNALS.CAPTURED_PIECE] = self.metadata[Move.SIGNALS.SPAWN_PIECE]

        # copying a possible specified spawn loaction
        if( Move.SIGNALS.SPAWN_POSITION in self.metadata ):
            ret.metadata[Move.SIGNALS.CAPTURED_POSITION] = self.metadata[Move.SIGNALS.SPAWN_POSITION]

        if( Move.SIGNALS.ADDITIONAL_MOVE in self.metadata.keys() ):
            ret.metadata[Move.SIGNALS.ADDITIONAL_MOVE] = self.metadata[Move.SIGNALS.ADDITIONAL_MOVE]

        return ret

    def has_element(self, element : 'Move.SIGNALS') -> bool:
        assert isinstance(element, Move.SIGNALS)
        buffer = element in self.metadata.keys()
        if( buffer == False ):
            return False
        return not self.metadata[element] is None

    def visualise(self) -> str:
        ret = ''
        ret += self.piece.color.name
        ret += ' '
        ret += self.piece.piece.name
        ret += ": "
        ret += self.old_position.to_str()
        ret += " -> "
        ret += self.new_position.to_str()
        ret += ' | '
        ret += str(self.metadata)
        return ret

    is_move_inverted : bool = False
    piece : 'GameLogic.Piece'
    notation : str = ""
    old_position : 'Position'
    new_position : 'Position'
    # used to save everything else that's happening during a move e.g. which piece was captured, a second move for the rook when the king castles etc
    metadata : dict = {}


# responsible for saving/loading games, handling the move currently displayed
class GameManager:
    @staticmethod
    def setup() -> None:
        GameManager.setup_pieces()

    @staticmethod
    def setup_pieces() -> None:
        data : dict[str,list[str]] = Config.default_setup
        for color in COLOR:
            buffer = data[color.name.lower()]
            for i in buffer:
                piece = PIECES.get_name(i)
                for j in buffer[i]:
                    GameManager.spawn(GameLogic.Piece(piece=piece, color=color), Position(j))

    @staticmethod
    def start_game() -> None:
        GameLogic.setup_pieces()

    @staticmethod
    def end_game() -> None:
        pass

    @staticmethod
    def revert_move() -> None:
        assert GameManager.last_played_move_index < 0
        if( GameManager.last_played_move_index < -len(GameManager.played_moves) ):
            raise Exception("no more moves to revert")
        GameManager.execute_move( GameManager.played_moves[GameManager.last_played_move_index].invert(), False )
        GameManager.last_played_move_index -= 1
        pass

    @staticmethod
    def advance_move() -> None:
        if( GameManager.last_played_move_index == -1 ):
            raise Exception("No more moves to redo")
        assert GameManager.last_played_move_index < 0
        GameManager.last_played_move_index += 1
        GameManager.execute_move( GameManager.played_moves[GameManager.last_played_move_index], False )

    @staticmethod  # player move is used to indicate whether the move being executed was explicitly played by the player or is used to revert/redo a move
    def execute_move(move : 'Move', player_move : bool = True) -> None:
        assert isinstance(move, Move)

        # a player has made a move while not the latest move was displayed
        if( player_move == True and GameManager.last_played_move_index != -1 ):
            GameManager.played_moves = GameManager.played_moves[:GameManager.last_played_move_index+1]
            GameManager.last_played_move_index = -1
            try:
                print(f"clipping last moves; new last move{GameManager.played_moves[-1].notation}")
            except Exception as e:
                print(e)

        drawcalls : list['DrawCall'] = []

        # capturing a piece
        if( Move.SIGNALS.CAPTURED_PIECE in move.metadata ):
            position_ = move.new_position
            if( Move.SIGNALS.CAPTURED_POSITION in move.metadata ):
                position_ = move.metadata[Move.SIGNALS.CAPTURED_POSITION]
            print(f"l587; capture on {position_}")
            GameLogic.capture( position_ )
            drawcalls.append( DrawCall(piece=GameLogic.get_piece(position_), position1=position_, mode=DrawCall.Mode.DESTROY) )

        # moving the original piece
        print(f"moving {move.piece}: {move.old_position} -> {move.new_position}")
        GameLogic.move(move.old_position, move.new_position)
        drawcalls.append( DrawCall(piece=GameLogic.get_piece(move.new_position), position1=move.old_position, position_additional=move.new_position, mode=DrawCall.Mode.MOVE) )

        # spawning a new piece
        if( Move.SIGNALS.SPAWN_PIECE in move.metadata.keys() ):
            position_ = move.old_position
            if( Move.SIGNALS.SPAWN_POSITION in move.metadata ):
                position_ = move.metadata[Move.SIGNALS.SPAWN_POSITION]

            print(f"l600; new piece '{move.metadata[Move.SIGNALS.SPAWN_PIECE]}' on {position_}")
            GameLogic.spawn_piece( name=move.metadata[Move.SIGNALS.SPAWN_PIECE].piece, color=move.metadata[Move.SIGNALS.SPAWN_PIECE].color, position=position_ )
            drawcalls.append( DrawCall( piece=move.metadata[Move.SIGNALS.SPAWN_PIECE], mode=DrawCall.Mode.CREATE, position1=position_ ) )

        # used for castling
        if( Move.SIGNALS.ADDITIONAL_MOVE in move.metadata ):
            print(f"additional move")
            GameManager.execute_move( move.metadata[Move.SIGNALS.ADDITIONAL_MOVE], False )

        RenderedBoard.update_pieces(drawcalls)

        if( move.is_move_inverted == False and player_move == True ):
            GameManager.played_moves.append( move )

        print(f"move executed: '{move.visualise()}';\ninversion: {move.is_move_inverted};\n")
        #print("current board: ")
        #print(GameLogic.visualise())

        # state variables are overwritten so allowed moves are cleared when a move is reverted or advanced
        GameManager.active_color = COLOR.invert(GameManager.active_color)
        RenderedBoard.clear_allowed_moves()
        GameManager.active_position = None
        GameManager.allowed_moves_displayed = False
        GameManager.allowed_moves_current = []

    @staticmethod
    def spawn(piece : 'GameLogic.Piece', position : 'Position') -> list['DrawCall']:
        GameLogic.spawn_piece(name=piece.piece, color=piece.color, position=position)
        drawcall = DrawCall(piece=piece, position1=position, mode=DrawCall.Mode.CREATE)
        RenderedBoard.update_pieces([drawcall])

    @staticmethod
    def capture(position : 'Position'):
        pass

    @staticmethod
    def save(filename : str) -> None:
        pass

    @staticmethod
    def load(filename : str) -> None:
        pass

    @staticmethod
    def click(position : 'Position'):
        if( GameManager.allowed_moves_displayed ):
            displayed_moves = [f.new_position for f in GameManager.allowed_moves_current]
            # an indicator for a possible move has been clicked
            if( position in displayed_moves ):
                flag = False
                for i in GameManager.allowed_moves_current:
                    if( i.new_position == position ):
                        GameManager.execute_move(i)
                        flag = True
                        break
                assert flag == True, "excluding changes/inconsistent lists from possibilities"
                GameManager.allowed_moves_displayed = False
                GameManager.active_position = None
                GameManager.allowed_moves_current = []

            # this piece whose legal moves are being displayed is clicked again; no action required
            elif( position == GameManager.active_position ):
                pass

            # another piece of the same color is being clicked; its allowed moves are to be displayed
            elif(GameLogic.square_occupied(position) and not GameManager.active_position == position):
                if( GameLogic.get_piece(position).color == GameManager.active_color ):
                    GameManager.active_position = position
                    GameManager.allowed_moves_current = GameLogic.MoveGen.unchecked_moves(position=position)

                    RenderedBoard.render_allowed_moves( [f.new_position for f in GameManager.allowed_moves_current], False, True )

            # a square has been clicked where the active piece cannot move; allowed moves are to be hidden
            else:
                GameManager.allowed_moves_displayed = False
                GameManager.active_position = None
                GameManager.allowed_moves_current = []

        # no allowed move indicators are currently being displayed
        else:
            # if a piece is clicked, its possible moves should be rendered
            if( GameLogic.square_occupied(position) ):
                if( GameLogic.get_piece(position).color == GameManager.active_color ):
                    GameManager.allowed_moves_displayed = True
                    GameManager.active_position = position
                    GameManager.allowed_moves_current = GameLogic.MoveGen.unchecked_moves(position=position)
                    RenderedBoard.render_allowed_moves( [f.new_position for f in GameManager.allowed_moves_current] )

 
    active_position : 'Position'
    active_color : 'COLOR' = COLOR.WHITE
    allowed_moves_displayed : bool = False
    allowed_moves_current : list['Move'] = []

    played_moves : list['Move'] = []
    last_played_move_index : int = -1 # denotes a position in 'played_moves'


class DrawCall:
    class Mode(Enum):
        CREATE = 0
        DESTROY = 1
        MOVE = 2
        PROMOTE = 3
        PROMOTE_MOVE = 4

    def __init__(self, piece : 'GameLogic.Piece', position1 : 'Position', mode : 'DrawCall.Mode', position_additional = None, new_piece = None):
        self.piece = piece
        self.position1 = position1
        self.mode = mode
        self.position_additional = position_additional
        self.new_piece = new_piece
        # to be removed before finalisation
        if( mode != DrawCall.Mode.PROMOTE and mode != DrawCall.Mode.PROMOTE_MOVE ):
            assert new_piece is None
        else:
            assert not piece == new_piece
        if( mode == DrawCall.Mode.MOVE or mode == DrawCall.Mode.PROMOTE_MOVE ):
            assert not position_additional is None, "in case of a move, a target quare should be specified"
        else:
            assert position_additional is None

    piece : 'GameLogic.Piece'
    new_piece : 'GameLogic' # in case of promotions
    position1 : 'Position' # used as primary position variable
    position_additional : 'Position' # in case of a move this marks the target square
    mode : 'DrawCall.Mode'

    render_tag = None

#
class RenderedBoard:
    @staticmethod  # turns coordinates into a playing field and hands it over to game logic
    def click_handler(x : int, y : int) -> None:
        # offset because of the edges of the board rectangles
        x -= Config.child_window_pixel_offset
        y -= Config.child_window_pixel_offset

        if( x < RenderedBoard.x1 or y < RenderedBoard.y1 or x > RenderedBoard.x2 or y > RenderedBoard.y2 ):
            return

        x -= RenderedBoard.x1
        y -= RenderedBoard.y1

        x /= RenderedBoard.field_size()
        y /= RenderedBoard.field_size()

        GameManager.click( Position((int(x),int(y))) )

    @staticmethod
    def render_allowed_moves(moves : list['Position'], redraw_all : bool = False, delete_old : bool = True) -> None:
        field_size = RenderedBoard.field_size()
        to_be_deleted = []

        # deleting no longer used indicators ( word used for rendered indicators of allowed moves )
        if( delete_old ):
            for i in RenderedBoard.allowed_moves_rendered:
                if( not i in moves ):
                    to_be_deleted.append(i)
        # adding new indicators to the Board list
        for i in moves:
            if( not i in RenderedBoard.allowed_moves_rendered ):
                RenderedBoard.allowed_moves_rendered[i] = None

        # deleting indicators from the window and the respective pair out of the list
        for i in to_be_deleted:
            if(  dpg.does_item_exist( RenderedBoard.allowed_moves_rendered[i] )  ):
                dpg.delete_item( RenderedBoard.allowed_moves_rendered[i] )
            del RenderedBoard.allowed_moves_rendered[i]

        # updating indicators
        for i in RenderedBoard.allowed_moves_rendered:
            # conditions for deleting an indicator
            if( redraw_all and not RenderedBoard.allowed_moves_rendered[i] is None ):
                dpg.delete_item( RenderedBoard.allowed_moves_rendered[i] )

            # making sure no second indicator is drawn on top of an existing one to avoid an indicator whose tag is not saved
            if( redraw_all == True or RenderedBoard.allowed_moves_rendered[i] is None ):
                RenderedBoard.allowed_moves_rendered[i] = dpg.draw_circle(
                    center=( RenderedBoard.x1 + (i.file + 0.5) * field_size, RenderedBoard.y1 + (i.rank + 0.5) * field_size ),
                    radius=field_size * 0.2, thickness=5, color=[Config.allowed_moves_indicator_color], parent=RenderedBoard.allowed_moves
                )

    @staticmethod
    def rerender_allowed_moves() -> None:
        RenderedBoard.render_allowed_moves( moves=RenderedBoard.allowed_moves_rendered.keys(), redraw_all=True, delete_old=True )

    @staticmethod
    def clear_allowed_moves() -> None:
        for i in RenderedBoard.allowed_moves_rendered.values():
            if(dpg.does_item_exist(i)):
                dpg.delete_item(i)
        RenderedBoard.allowed_moves_rendered.clear()

    @staticmethod
    def update_dimensions():
        # updating info variables
        buffer = Config.chess_board_fields_per_axis + 2 * Config.chess_board_relative_to_square_label_size
        field_size : int = int(  min( RenderedBoard.width(), RenderedBoard.height()-Config.child_window_spacer)  /  buffer  )
        RenderedBoard.board_dimension = field_size * Config.chess_board_fields_per_axis
        RenderedBoard.x1 = ( RenderedBoard.width() - RenderedBoard.board_dimension ) / 2
        RenderedBoard.y1 = ( RenderedBoard.height() - RenderedBoard.board_dimension ) / 2
        RenderedBoard.x2 = RenderedBoard.x1 + RenderedBoard.board_dimension
        RenderedBoard.y2 = RenderedBoard.y1 + RenderedBoard.board_dimension

    @staticmethod
    def render_board(clear_previous : bool = True) -> None:
        field_size = RenderedBoard.field_size()

        tag_buffer : list[int] = []
        # drawing the actual board
        for i in range(Config.chess_board_fields_per_axis):
            for j in range(Config.chess_board_fields_per_axis):
                # this ensures the 'pattern' is shifted by 1 field each row
                if( (i + j) % 2 == 0 ):
                    tag_buffer.append(
                        dpg.draw_rectangle( pmin=(RenderedBoard.x1+j*field_size,RenderedBoard.y1+i*field_size), 
                                            pmax=(RenderedBoard.x1+(j+1)*field_size-1,RenderedBoard.y1+(i+1)*field_size-1),
                                            fill=Config.chess_board_color1, color=Config.chess_board_color1, parent=RenderedBoard.board_layer )
                    )
                else:
                    tag_buffer.append(
                        dpg.draw_rectangle( pmin=(RenderedBoard.x1+j*field_size,RenderedBoard.y1+i*field_size), 
                                            pmax=(RenderedBoard.x1+(j+1)*field_size-1,RenderedBoard.y1+(i+1)*field_size-1),
                                            fill=Config.chess_board_color2, color=Config.chess_board_color2, parent=RenderedBoard.board_layer )
                    )

        # adding labels for ranks and file
        label_tag_buffer = []
        label_size = field_size * Config.chess_board_relative_to_square_label_size
        for i in range(Config.chess_board_fields_per_axis):
            # left side
            label_tag_buffer.append(
                dpg.draw_text(pos=(RenderedBoard.x1-label_size, RenderedBoard.y1+field_size*(i+(1-Config.chess_board_relative_to_square_label_size)/2)),
                              text=str(-i+Config.chess_board_fields_per_axis), size=int(label_size), parent=RenderedBoard.board_layer)
            )
            # right side
            label_tag_buffer.append(                      # 0.5 is roughly 1 - (<width of rendered number>/<height of rendered number>); this appears symmetric
                dpg.draw_text(  pos= ( RenderedBoard.x2+label_size*0.5, RenderedBoard.y1+field_size*(i+(1-Config.chess_board_relative_to_square_label_size)/2) ) ,
                              text=str(-i+Config.chess_board_fields_per_axis),  size=int(label_size),  parent=RenderedBoard.board_layer)
            )
            # top
            label_tag_buffer.append(
                dpg.draw_text(pos=( RenderedBoard.x1 + field_size * i + field_size * 0.5 ,  RenderedBoard.y1 - label_size * 1.2),
                              text=str(string.ascii_uppercase)[i], size=int(label_size),
                              parent=RenderedBoard.board_layer)
            )
            # bottom
            label_tag_buffer.append(
                dpg.draw_text(pos=( RenderedBoard.x1 + field_size * i + field_size * 0.5 ,  RenderedBoard.y2 ),
                              text=str(string.ascii_uppercase)[i], size=int(label_size),
                              parent=RenderedBoard.board_layer)
            )


        if(clear_previous == True):
            # clearing board squares
            for i in RenderedBoard.rendered_board_squares:
                if(dpg.does_item_exist(i)):
                    dpg.delete_item(i)
            RenderedBoard.rendered_board_squares = tag_buffer

            # clearing labeling
            for i in RenderedBoard.rendered_board_labels:
                if(dpg.does_item_exist(i)):
                    dpg.delete_item(i)
            RenderedBoard.rendered_board_labels = label_tag_buffer


    @staticmethod # used to render update changes to gui and rerender pieces in case of
    def render_pieces(update_list : list[int] = [], force_rerender : bool = True) -> None:
        # piece should not cover a square from one side to the opposite
        usable_space = RenderedBoard.field_size() * Config.chess_piece_allowed_relative_space
        #print(f"current board coords: {RenderedBoard.x1}|{RenderedBoard.y1}   {RenderedBoard.x2}|{RenderedBoard.y2}")

        #if( force_rerender == True or update_list == [] ):
        #    update_list = list(range(len(RenderedBoard.pieces_rendered)))

        def render_element(element : 'DrawCall') -> None:
            width, height = Textures.get_dimensions( element.piece.texture_tag() )
            #print(f"{i.piece.color.name} {i.piece.piece.name} on {i.current_position.to_str()}: tag {i.piece.texture_tag()}; width {width}px; height {height}px")

            # adjusting offset for board and then the piece's current position
            ox = RenderedBoard.x1 + RenderedBoard.field_size() * element.position1.file
            oy = RenderedBoard.y1 + RenderedBoard.field_size() * element.position1.rank
            #print(f"offset: [{ox}|{oy}]; dimension: {width}×{height}")

            # scaling down texture width and height to fit within the allocated portion of the square
            divisor = max(width, height) / usable_space
            width /= divisor
            height /= divisor

            # centering image in the square
            ox += (RenderedBoard.field_size() - width) / 2
            oy += (RenderedBoard.field_size() - height) / 2

            buffer = element.render_tag
            # drawing the piece
            element.render_tag = dpg.draw_image(
                pmin=(ox,oy), pmax=(ox+width,oy+height), texture_tag=element.piece.texture_tag(), parent=RenderedBoard.pieces_layer
            )

            if( not buffer is None ):
                #print("attempt to delete old pic")
                if( dpg.does_item_exist( buffer ) ):
                    dpg.delete_item( buffer )


        if( force_rerender == True or update_list == []):
            for i in RenderedBoard.pieces_rendered:
                render_element(i)

        else:
            for i in update_list:
                t1 = render_element(i())


    @staticmethod
    def clear_pieces():
        for i in RenderedBoard.pieces_rendered:
            if( dpg.does_item_exist(i.rendered_tag) ):
                dpg.delete_item( i.rendered_tag )
            # new id needs to be filled in so when dpg allocates this id to something else and the draw call is used to redraw something an unrelated element may be removed
            i.rendered_tag = dpg.generate_uuid()

    @staticmethod # applies updates to the list (dict with key as drawcall and value as the dpg tag) to be rendered by 'render_pieces'
    def update_pieces(updates : list['DrawCall'], delete_old : bool = True) -> None:
        occupied : list['Position'] = [f.position1 for f in RenderedBoard.pieces_rendered]
        # used to save references to be handed over to 'render_pieces'
        refs : list = []
        for i in updates:
            if( i.mode == DrawCall.Mode.CREATE ):
                assert not i.position1 in occupied
                occupied.append( i.position1 )
                RenderedBoard.pieces_rendered.append(i)
                refs.append(  weakref.ref( RenderedBoard.pieces_rendered[-1] )  )

            elif( i.mode == DrawCall.Mode.DESTROY ):
                for j in range(len(RenderedBoard.pieces_rendered)):
                    # piece found
                    if( RenderedBoard.pieces_rendered[j].position1 == i.position1):
                        RenderedBoard.clear_element( RenderedBoard.pieces_rendered[j] )
                        del RenderedBoard.pieces_rendered[j]
                        occupied.remove( i.position1 )
                        break

            elif( i.mode == DrawCall.Mode.MOVE ):
                assert not i.position_additional in occupied
                # searching with indices becuase of weakreaf
                for j in range(len(RenderedBoard.pieces_rendered)):
                    # piece found
                    if( RenderedBoard.pieces_rendered[j].position1 == i.position1 and RenderedBoard.pieces_rendered[j].piece == i.piece):
                        assert RenderedBoard.pieces_rendered[j].piece == i.piece
                        occupied.remove( i.position1 )
                        occupied.append( i.position_additional )
                        RenderedBoard.pieces_rendered[j].position1 = i.position_additional
                        RenderedBoard.pieces_rendered[j].position_additional = None
                        refs.append(  weakref.ref( RenderedBoard.pieces_rendered[j] )  )
                        break

            elif( i.mode == DrawCall.Mode.PROMOTE ):
                assert i.piece != i.new_piece
                assert i.position_additional is None
                for j in range(len(RenderedBoard.pieces_rendered)):
                    # piece found
                    if( RenderedBoard.pieces_rendered[j].position1 == i.position1 and RenderedBoard.pieces_rendered[j].piece == i.piece):
                        RenderedBoard.pieces_rendered[j].piece = i.new_piece
                        RenderedBoard.pieces_rendered[j].new_piece = None
                        refs.append(  weakref.ref( RenderedBoard.pieces_rendered[j] )  )
                        break

            elif( i.mode == DrawCall.Mode.PROMOTE_MOVE ):
                for j in range(len(RenderedBoard.pieces_rendered)):
                    # piece found
                    if( RenderedBoard.pieces_rendered[j].position1 == i.position1 and RenderedBoard.pieces_rendered[j].piece == i.piece):
                        RenderedBoard.pieces_rendered[j].position1 = i.position_additional
                        RenderedBoard.pieces_rendered[j].position_additional = None
                        RenderedBoard.pieces_rendered[j].piece = i.new_piece
                        RenderedBoard.pieces_rendered[j].new_piece = None
                        occupied.remove( i.position1 )
                        occupied.append( i.position_additional )
                        refs.append(  weakref.ref( RenderedBoard.pieces_rendered[j] )  )
                        break

            else:
                raise Exception(f"undefined value of enum 'DrawCall.Mode': {i.mode}")

        RenderedBoard.render_pieces(refs, False)

    @staticmethod
    def clear_element(buffer) -> None:
        if( not buffer.render_tag is None ):
            if( dpg.does_item_exist(buffer.render_tag) ):
                dpg.delete_item(buffer.render_tag)

    @staticmethod
    def setup(parent_tag : int) -> None:
        with dpg.child_window(parent=parent_tag, tag=RenderedBoard.child_window, no_scroll_with_mouse=True, no_scrollbar=True):
            with dpg.drawlist(tag=RenderedBoard.drawlist, width=100, height=100):
                with dpg.draw_layer(tag=RenderedBoard.board_layer):
                    pass
                with dpg.draw_layer(tag=RenderedBoard.pieces_layer):
                    pass
                with dpg.draw_layer(tag=RenderedBoard.allowed_moves):
                    pass

    @staticmethod
    def resize(pos : tuple[int,int], width : int, height : int) -> None:
        dpg.configure_item(item=RenderedBoard.child_window, pos=pos, width=width, height=height)
        dpg.configure_item(item=RenderedBoard.drawlist, width=width, height=height-Config.child_window_spacer)

        RenderedBoard.update_dimensions()
        RenderedBoard.render_board(True)
        RenderedBoard.render_pieces()
        RenderedBoard.rerender_allowed_moves()

    @staticmethod
    def width() -> int:
        return dpg.get_item_width(RenderedBoard.drawlist)
    @staticmethod
    def height() -> int:
        return dpg.get_item_height(RenderedBoard.drawlist)
    @staticmethod
    def board_width() -> int:
        return RenderedBoard.x2 - RenderedBoard.x1
    @staticmethod
    def board_height() -> int:
        return RenderedBoard.y2 - RenderedBoard.y1
    @staticmethod
    def dimension() -> int:
        return RenderedBoard.board_dimension
    @staticmethod
    def field_size() -> int:
        return RenderedBoard.board_dimension / Config.chess_board_fields_per_axis

    x1 : int = 0 # x coordinate of the top left corner
    y1 : int = 0 # y coordinate         -"-

    x2 : int = 0 # x coordinate of the bottom right corner
    y2 : int = 0 # y coordinate           -"-
    board_dimension : int = 0 # excluding labels


    parent : int = 0 # tag of the dpg parent
    child_window : int = dpg.generate_uuid()
    drawlist : int = dpg.generate_uuid()  # tag of the drawlist

    board_layer : int = dpg.generate_uuid()
    rendered_board_squares : list[int] = []  # used to save dpg tags of the rectangles the rendered chess board is composed of
    rendered_board_labels : list[int] = [] # saves tags of labels for rows and columns on the edges of the board

    pieces_layer : int = dpg.generate_uuid()
    pieces_rendered : list['DrawCall'] = [] # key is the draw call containing the piece id and new position, the value represents the tag of the rendered dpg item

    allowed_moves : int = dpg.generate_uuid()
    allowed_moves_rendered : dict['Position',int] = {}
    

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
                dpg.add_button(tag=Menu.revert_button_tag, label="Revert Move", callback=GameManager.revert_move)
                dpg.add_button(tag=Menu.advance_button_tag, label="Redo Move", callback=GameManager.advance_move)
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

    @staticmethod
    def stop_game_button_click(callback, sender):
        pass
        dpg.configure_item(item=Menu.stop_game_button_tag, enabled=False)

    @staticmethod
    def save_game_button_click(callback, sender):
        pass

    @staticmethod
    def load_game_button_click(callback, sender):
        pass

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



def placeholder() -> None:
    pass

# holds information about a specific vertical element in 'Window'
class Element:
    tag : int | None
    resize_function = placeholder
    relative_size : float = 0
    current_coordinates : list[tuple[int,int]] = [(0, 0), (0, 0)]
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

        with dpg.handler_registry(tag=Window.global_handler_registry_tag):
            dpg.add_mouse_click_handler(callback=Window.mouse_click)

        with dpg.item_handler_registry(tag=Window.handler_registry_tag):
            dpg.add_item_resize_handler(callback=Window.resize)
        dpg.bind_item_handler_registry(Window.primary_window_tag, Window.handler_registry_tag)

        RenderedBoard.setup(Window.primary_window_tag)
        Menu.setup(Window.primary_window_tag)

        Window.resize(800,600)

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

    handler_registry_tag : int = dpg.generate_uuid()
    global_handler_registry_tag : int = dpg.generate_uuid()

    primary_window_tag : int = dpg.generate_uuid()

    element_proportion_sum : float = 0
    element_proportions : list['Element'] = [
        Element(tag=None, resize_function=Menu.resize, relative_size=4, current_coordinates=[(0,0),(0,0)], click_handler=None),
        Element(tag=None, resize_function=RenderedBoard.resize, relative_size=8, current_coordinates=[(0,0),(0,0)], click_handler=RenderedBoard.click_handler)
    ]



def main():
    Config.load("/home/conrad/Development/projects/pychess/config.json")
    Textures.load()

    Window.setup()

    GameLogic.init()
    GameManager.setup()


    dpg.create_viewport(title="Chess", large_icon=Config.large_icon, small_icon=Config.small_icon)
    dpg.show_viewport()
    dpg.setup_dearpygui()
    
    i = 0
    while dpg.is_dearpygui_running():
        dpg.render_dearpygui_frame()
        i += 1


main()

dpg.destroy_context()
