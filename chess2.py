#!/usr/bin/python3
import copy
import importlib.metadata

import dearpygui.dearpygui as dpg
from enum import Enum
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
    def __init__(self, value : list[int] | tuple[int,int] | str):
        if( type(value) == str ):
            self.from_str(value)
        elif( type(value) == list or type(value) == tuple ):
            self.file = value[0]
            self.rank = value[1]
        else:
            raise Exception(f"invalid parameter: {type(value)}")
        if( not self.legal() ):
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

    def __add__(self, other : 'Position') -> 'Position':
        return Position (( self.file + other.file, self.rank + other.rank ))

    def __eq__(self, other):
        return self.file == other.file and self.rank == other.rank

    def __hash__(self):
        return hash(self.file*Config.chess_board_fields_per_axis+self.rank)

    file : int  # denotes 'column'; usually named from 'a' (left side) to 'h' (right side). This program counts from 0 (left side) to 7 (right side)
    rank : int  # denotes 'row'; usually named from 1 (bottom) to 8 (top). Here they are named from 0 (top) to 7 (bottom)


class COLOR(Enum):
    BLACK = 0
    WHITE = 1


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
                return False

        def texture_tag(self) -> int:
            name = self.color.name.lower() + '-' + self.piece.name.lower()
            return Textures.get_texture_tag(name)

        color: 'COLOR'
        piece: 'PIECES'

    TEXTURES = {}


    class MoveGen:
        @staticmethod
        def unchecked_moves(position : 'Position', piece : 'GameLogic.Piece') -> list['Position']:
            return GameLogic.MoveGen.MOVE_FUNCTIONS[piece.name](position)

        @staticmethod
        def init():
            GameLogic.MoveGen.PAWN_PROMOTION_ROWS = {COLOR.WHITE : 0, COLOR.BLACK : Config.chess_board_fields_per_axis-1}
            # -1 because the count starts at 0; another -1 because it's the second to last row
            GameLogic.MoveGen.PAWN_STARTING_ROWS = {COLOR.BLACK : 1, COLOR.WHITE : Config.chess_board_fields_per_axis-2}
            GameLogic.MoveGen.PAWN_MOVE_DIRECTION = {COLOR.WHITE : -1, COLOR.BLACK : 1}   
            
            GameLogic.MoveGen.MOVE_FUNCTIONS = {PIECES.PAWN : GameLogic.MoveGen.pawn_moves, PIECES.KING : GameLogic.MoveGen.king_moves}      
            
        @staticmethod
        def pawn_moves(position : 'Position') -> list['Position']:
            moves = []
            return moves
            pass

        @staticmethod
        def knight_moves(position : 'Position') -> list['Position']:
            pass

        @staticmethod
        def king_moves(position : 'Position') -> list['Position']:
            possiblities = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
            moves = []
            for i in possibilities:
                try:
                    buffer = position + Position(i)
                    moves.append(buffer)
                # an exception means that the position is out of bounds
                except:
                    pass
            return moves


        PAWN_PROMOTION_ROWS : dict
        PAWN_MOVE_DIRECTION : dict
        PAWN_STARTING_ROWS : dict
        MOVE_FUNCTIONS : dict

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
        piece = GameLogic.get_piece(old_position)
        if( piece is None ):
            raise Exception(f"no piece to be moved from {old_position.to_str()}")

        if( GameLogic.square_occupied(new_position) and allow_captures == False ):
            raise Exception(f"piece would need to be captured")

        if( GameLogic.square_occupied(new_position) ):
            GameLogic.capture(new_position)

        GameLogic.board[new_position.file][new_position.rank] = piece
        GameLogic.board[old_position.file][old_position.rank] = None
        
        drawcall = DrawCall(piece=piece, old_position=old_position, current_position=new_position, delete_piece=False)
        RenderedBoard.update_pieces([drawcall])
        pass

    @staticmethod
    def capture(position : 'Position') -> None:
        piece = GameLogic.get_piece(position)
        if( piece is None ):
            raise Exception(f"square {position.to_str()} is empty")

        drawcall = DrawCall(piece=piece, old_position=position, current_position=position, delete_piece=True)
        RenderedBoard.update_pieces([drawcall])

    @staticmethod
    def spawn_piece(name : 'PIECES', color : 'COLOR', position : 'Position') -> None:
        if( GameLogic.square_occupied(position) ):
            logging.warning(f"failed to spawn in {color.name} {name.name} on '{position.to_str}'")
            raise Exception(f"square '{position.to_str()}' occupied")

        piece = GameLogic.Piece(color, name)
        GameLogic.board[position.file][position.rank] = piece
        drawcall = DrawCall(piece=piece, old_position=position, current_position=position, delete_piece=False)
        RenderedBoard.update_pieces([drawcall])

    @staticmethod
    def promote_piece(position : 'Position', piece : 'GameLogic.Piece'):
        if( not GameLogic.square_occupied(position) ):
            raise Exception(f"promotion attempt at '{position.to_str()}' failed")

        if( GameLogic.get_piece(position) == piece ):
            logging.warning(f"Promotion attempt on '{position.to_str()}': Cannot promote piece to itself")

        GameLogic.board[position.file][position.rank] = piece
        drawcall = DrawCall(piece=piece, old_position=position, current_position=position, delete_piece=False)
        RenderedBoard.update_pieces([drawcall])


    @staticmethod
    def square_occupied(position : 'Position') -> bool:
        assert position.legal()
        return not GameLogic.board[position.file][position.rank] is None

    @staticmethod
    def get_piece(position : 'Position'):
        assert position.legal()
        return GameLogic.board[position.file][position.rank]

    @staticmethod
    def execute_drawcalls() -> None:
        RenderedBoard.update_pieces(GameLogic.drawcall_buffer)
        GameLogic.drawcall_buffer.clear()

    board : list[list]
    drawcall_buffer : list['DrawCall'] = []

# responsible for saving/loading games, handling the move currently displayed
class GameManager:
    class Move:
        def __init__(self, piece : 'GameLogic.Piece', old_position : 'Position', mew_position : 'Position', notation_hints : list[str], additional_data : dict):
            self.piece = piece
            self.old_position = old_position
            self.new_position = new_position
            self.metadata = additional_data
            
        def execute_move() -> None:
            pass

        def revert_move() -> None:
            pass

        # creates a list of 'DrawCall'-objects which execute the move graphically
        def generate_drawcalls() -> list['DrawCall']:
            pass

        piece : 'GameLogic.Piece'
        notation : str
        old_posiion : 'Position'
        new_position : 'Position'
        # used to save everything else that's happening during a move e.g. which piece was captured, a second move for the rook when the king castles
        metadata : dict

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
                    GameLogic.spawn_piece(piece, color, Position(j))
            
    @staticmethod
    def start_game() -> None:
        pass

    @staticmethod
    def end_game() -> None:
        pass

    @staticmethod
    def revert_move() -> None:
        pass

    @staticmethod
    def advance_move() -> None:
        pass

    @staticmethod
    def execute_displayed_move(position : 'Position') -> None:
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
            if( position in GameManager.allowed_moves_current ):
                GameManager.execute_displayed_move(  )

    active_position : 'Position'
    active_color : 'COLOR' = COLOR.WHITE
    allowed_moves_displayed : bool = False
    allowed_moves_current : list['Position'] = []


class DrawCall:
    def __init__(self, piece : 'PIECE', old_position : 'Position', current_position : 'Position', delete_piece : bool):
        self.piece = piece
        self.old_position = old_position
        self.current_position = current_position
        self.delete_piece = delete_piece
        self.rendered_tag = dpg.generate_uuid()

    def __eq__(self, other) -> bool:
        #print("comparison at 'DrawCall'")
        try:
            return self.piece == other.piece and self.current_position == other.current_position and self.delete_piece == other.delete_piece
        except:
            return False

    def invert(self) -> 'DrawCall':
        ret = DrawCall(piece=self.piece, old_position=self.current_position, current_position=self.old_position, delete_piece=False)
        ret.rendered_tag = self.rendered_tag

        if( self.delete_piece == True ):
            # this avoids moving another piece
            self.old_position = self.current_position
        return ret

    @staticmethod
    def combine(var1 : 'DrawCall', var2 : 'DrawCall') -> 'DrawCall':
        if( not var1.current_position == var2.old_position ):
            raise Exception(f"Combining two 'DrawCall'-Objects failed: incoherent positions ")
        var2.old_position = var1.old_position
        var2.delete_piece = var1.delete_piece or var2.delete_piece
        return var2


    piece : 'GameLogic.Piece'
    current_position : 'Position'
    old_position : 'Position'
    rendered_tag : int
    delete_piece : bool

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
        for pos in moves:
            if( redraw_all or not pos in RenderedBoard.allowed_moves_rendered.keys() ):
                if( pos in RenderedBoard.allowed_moves_rendered.keys() ):
                    if( dpg.does_item_exist(RenderedBoard.allowed_moves_rendered[pos]) ):
                        dpg.delete_item( RenderedBoard.allowed_moves_rendered[pos] )
                RenderedBoard.allowed_moves_rendered[ pos ] = dpg.draw_circle(
                    center=(RenderedBoard.x1 + field_size * (pos.file + 0.5), RenderedBoard.y1 + field_size * (pos.rank + 0.5)), radius=field_size*0.2,
                    color=Config.allowed_moves_indicator_color, thickness=5, parent=RenderedBoard.allowed_moves
                )
        if( delete_old ):
            for pos in RenderedBoard.allowed_moves_rendered.keys():
                if( dpg.does_item_exist(RenderedBoard.allowed_moves_rendered[pos]) and not pos in moves ):
                    dpg.delete_item( RenderedBoard.allowed_moves_rendered[pos] )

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
                        dpg.draw_rectangle( pmin=(RenderedBoard.x1+j*field_size,RenderedBoard.y1+i*field_size), pmax=(RenderedBoard.x1+(j+1)*field_size-1,RenderedBoard.y1+(i+1)*field_size-1),
                                            fill=Config.chess_board_color1, color=Config.chess_board_color1, parent=RenderedBoard.board_layer )
                    )
                else:
                    tag_buffer.append(
                        dpg.draw_rectangle( pmin=(RenderedBoard.x1+j*field_size,RenderedBoard.y1+i*field_size), pmax=(RenderedBoard.x1+(j+1)*field_size-1,RenderedBoard.y1+(i+1)*field_size-1),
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

        if( force_rerender == True or update_list == [] ):
            update_list = list(range(len(RenderedBoard.pieces_rendered)))

        for i in update_list:
            width, height = Textures.get_dimensions( RenderedBoard.pieces_rendered[i].piece.texture_tag() )
            #print(f"{i.piece.color.name} {i.piece.piece.name} on {i.current_position.to_str()}: tag {i.piece.texture_tag()}; width {width}px; height {height}px")

            # adjusting offset for board and then the piece's current position
            ox = RenderedBoard.x1 + RenderedBoard.field_size() * RenderedBoard.pieces_rendered[i].current_position.file
            oy = RenderedBoard.y1 + RenderedBoard.field_size() * RenderedBoard.pieces_rendered[i].current_position.rank
            #print(f"offset: [{ox}|{oy}]; dimension: {width}×{height}")

            # scaling down texture width and height to fit within the allocated portion of the square
            divisor = max(width, height) / usable_space
            width /= divisor
            height /= divisor

            # centering image in the square
            ox += (RenderedBoard.field_size() - width) / 2
            oy += (RenderedBoard.field_size() - height) / 2

            # draw the piece
            buffer = RenderedBoard.pieces_rendered[i].rendered_tag
            if( RenderedBoard.pieces_rendered[i].delete_piece == False ):
                RenderedBoard.pieces_rendered[i].rendered_tag = dpg.draw_image(
                    pmin=(ox,oy), pmax=(ox+width,oy+height), texture_tag=RenderedBoard.pieces_rendered[i].piece.texture_tag(), parent=RenderedBoard.pieces_layer
                )

            if( True):
                if( dpg.does_item_exist( buffer ) ):
                    dpg.delete_item( buffer )
        pass

    @staticmethod
    def clear_pieces():
        for i in RenderedBoard.pieces_rendered:
            if( dpg.does_item_exist(i.rendered_tag) ):
                dpg.delete_item( i.rendered_tag )
            # new id needs to be filled in so when dpg allocates this id to something else and the draw call is used to redraw something an unrelated element may be removed
            i.rendered_tag = dpg.generate_uuid()

    @staticmethod # applies updates to the list (dict with key as drawcall and value as the dpg tag) to be rendered by 'render_pieces'
    def update_pieces(updates : list['DrawCall'], delete_old : bool = True) -> None:
        # used to save dpg tags of rendered pieces getting replaced (captured) on their square by another piece
        delete_buffer : list[int] = []
        update_list : list[int] = []
        items_to_be_removed : list['DrawCall'] = []

        occupied_positions : list['Position'] = [ f.current_position for f in RenderedBoard.pieces_rendered]
        for i in updates:
            # deleting draw call and saving tag to be removed later
            if( i.delete_piece ):
                for j in RenderedBoard.pieces_rendered:
                    if( j.current_position == i.current_position ):
                        j.delete_piece = True
                        delete_buffer.append( j.rendered_tag )
                        items_to_be_removed.append(j)  # item can't be removed now since render_pieces receives a list of positions
                        break

            # draw call is already registered with the class
            elif( i in RenderedBoard.pieces_rendered ):
                print("null action")

            # piece needs to be moved
            elif( i.old_position in occupied_positions ):
                for j in range(len(RenderedBoard.pieces_rendered)):
                    # piece with specified old location found
                    if( RenderedBoard.pieces_rendered[j].current_position == i.old_position ):
                        occupied_positions[ occupied_positions.index(i.old_position) ] = i.current_position
                        RenderedBoard.pieces_rendered[j].old_position = i.old_position
                        RenderedBoard.pieces_rendered[j].current_position = i.current_position
                        RenderedBoard.pieces_rendered[j].piece = i.piece
                        update_list.append(j)

            # add new drawcall for piece
            elif( not i.current_position in occupied_positions ):
                RenderedBoard.pieces_rendered.append( i )
                update_list.append( len(RenderedBoard.pieces_rendered)-1 )

            # none of the above cases; no action intended
            else:
                print("undefined case")

        RenderedBoard.render_pieces(update_list=update_list, force_rerender=False)

        for i in items_to_be_removed:
            RenderedBoard.pieces_rendered.remove( i )

        # deleting old pieces after rendering the new, so the pieces do not disappear and or shift the indexes provided to render_pieces
        if (delete_old):
            for i in delete_buffer:
                if(dpg.does_item_exist(i)):
                    dpg.delete_item(i)

    @staticmethod
    def clear() -> None:
        pass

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
            with dpg.child_window(tag=Window.t1):
                pass
        dpg.set_primary_window(window=Window.primary_window_tag, value=True)

        with dpg.handler_registry(tag=Window.global_handler_registry_tag):
            dpg.add_mouse_click_handler(callback=Window.mouse_click)

        with dpg.item_handler_registry(tag=Window.handler_registry_tag):
            dpg.add_item_resize_handler(callback=Window.resize)
        dpg.bind_item_handler_registry(Window.primary_window_tag, Window.handler_registry_tag)

        RenderedBoard.setup(Window.primary_window_tag)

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

    t1 : int = dpg.generate_uuid()
    handler_registry_tag : int = dpg.generate_uuid()
    global_handler_registry_tag : int = dpg.generate_uuid()

    primary_window_tag : int = dpg.generate_uuid()

    element_proportion_sum : float = 0
    element_proportions : list['Element'] = [
        Element(tag=t1, resize_function=None, relative_size=4, current_coordinates=[(0,0),(0,0)], click_handler=None),
        #Element(tag=None, resize_function=Menu.resize, relative_size=4, current_coordinates=[(0,0),(0,0)], click_handler=None),
        Element(tag=None, resize_function=RenderedBoard.resize, relative_size=8, current_coordinates=[(0,0),(0,0)], click_handler=RenderedBoard.click_handler)
    ]


def loop_test(i):
    if( i % 200 == 80 ):
            #test = DrawCall(piece=GameLogic.Piece(COLOR.WHITE, PIECES.KING), old_position=Position((2, 2)),
            #                current_position=Position((1, 1)), delete_piece=False)
            #test2 = DrawCall(piece=GameLogic.Piece(COLOR.BLACK, PIECES.KING), old_position=Position((1, 1)),
            #                current_position=Position((1, 1)), delete_piece=True)
            #RenderedBoard.update_pieces([test,test2])
        GameLogic.move( Position((2,2)), Position((1,1)), True )
        GameLogic.promote_piece( Position((1,1)), GameLogic.Piece(COLOR.BLACK, PIECES.KNIGHT) )
    if( i % 200 == 180 ):
            #test = DrawCall(piece=GameLogic.Piece(COLOR.WHITE, PIECES.KING), old_position=Position((1, 1)),
            #                current_position=Position((2, 2)), delete_piece=False)
            #RenderedBoard.update_pieces([test])
        GameLogic.move( Position((1,1)), Position((2,2)) )
        GameLogic.promote_piece( Position((2,2)), GameLogic.Piece(COLOR.WHITE, PIECES.ROOK) )

import random

def main():
    Config.load("/home/conrad/Development/projects/pychess/config.json")
    Textures.load()

    Window.setup()

    GameLogic.init()
    GameManager.setup()


    dpg.create_viewport(title="Chess", large_icon=Config.large_icon, small_icon=Config.small_icon)
    dpg.show_viewport()
    dpg.setup_dearpygui()
    
    #b = [f+'1' for f in "ABCDEFGH"] + [f+'2' for f in "ABCDEFGH"] + [f+'7' for f in "ABCDEFGH"] + [f+'8' for f in "ABCDEFGH"]
    #pos = [Position(f) for f in list( b ) ]
    i = 0
    while dpg.is_dearpygui_running():
        #loop_test(i)
        #if( i % 100 == 0 ):
        #    c = random.choice(pos)
        #    GameLogic.capture(c)
        #    pos.remove(c)
        #if( pos == [] ):
        #    break
        dpg.render_dearpygui_frame()
        i += 1


main()

dpg.destroy_context()
