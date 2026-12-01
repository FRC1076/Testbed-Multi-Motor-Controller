import board
#import displayio       # For OLED
#import terminalio       # For OLED
#from adafruit_display_text import label       # For OLED
#from i2cdisplaybus import I2CDisplayBus       # For OLED
#import busio       # For OLED
#import adafruit_displayio_ssd1306       # For OLED
import neopixel       # For NEO Pixel
if board.board_id == 'raspberry_pi_pico':
    import raspberry_pi_pico as hw
    import digitalio
elif board.board_id == 'adafruit_feather_rp2040':
    import feather_rp2040 as hw
import config as cfg

class IndicatorLight:
    def __init__(self, hw, pi_pico=True, cycles_per_toggle=10):
        # This is set up to be a base class and to work on a Pi Pico.
        self.cycle_count = 0
        self.CYCLES_PER_BLINK = cycles_per_toggle
        self.light_state = False
        if pi_pico:
            self.indicator_pixel = digitalio.DigitalInOut(hw.INDICATOR_LIGHT_PIN)
            self.indicator_pixel.switch_to_output()

    def update_light(self, light_state):
        self.indicator_pixel.value = light_state

    def show_on(self):
        self.cycle_count = (self.cycle_count + 1) % self.CYCLES_PER_BLINK
        if self.cycle_count == 0:
            self.light_state = not self.light_state
            self.update_light(self.light_state)

class FeatherIndicatorLight(IndicatorLight):
    def __init__(self, hw):
        super().__init__(hw, pi_pico=False)
        self.indicator_pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=100)
        self.ON = (127, 0, 127) # Purple
        self.OFF = (0,0,0)

    def update_light(self, light_state):
        if light_state:
            COLOR = self.ON
        else:
            COLOR = self.OFF
        self.indicator_pixel[0] = COLOR

# Indicator Light Factory
if board.board_id == 'raspberry_pi_pico':
    indicator = IndicatorLight(hw)
elif board.board_id == 'adafruit_feather_rp2040':
    indicator = FeatherIndicatorLight(hw)

class Display:
    def __init__(self, modes, logging=False, blinking=False, cycles_per_toggle=10):
        self.modes = modes
        self.logging = logging
        self.blinking = blinking
        if self.blinking:
            self.CYCLES_PER_BLINK = cycles_per_toggle
            self.cycle_count = 0
            self.light_state = False
            print("Blinking on")
            print("Cycles per toggle:", cycles_per_toggle)

    def update_blink(self):
        if self.blinking:
            self.cycle_count = (self.cycle_count + 1) % self.CYCLES_PER_BLINK
            if self.cycle_count == 0:
                self.light_state = not self.light_state
            return self.light_state
        else:
            print("Blinking off")       # Honestly, if you get here, there's a problem
            return 0

    def log_mode_select(self, mode_number):
        print("Current mode selected:", self.modes[mode_number])
    
    def log_error(self, non_zeros):
        if self.logging:
            if len(non_zeros) == 1:
                print("Set Servo", non_zeros, "to zero to start.")
            elif len(non_zeros) == 0:
                print("No non_zeros")
                print("Error in code for starting errors")       # Honestly, if you get here, there's a problem
            else:
                print("Set Servos", non_zeros, "to zero to start.")

    def log_speed(self, speeds_and_directions):
        if self.logging:
            for (channel, (speed, direction)) in enumerate(speeds_and_directions):
                print(f"Servo {channel}: {speed * direction}")

    def log_no_mode(self):
        if self.logging:
            print("No mode has been selected")
    
    def separate_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)

    def same_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)

    def no_mode(self, speeds_and_directions, error_state=False, non_zeros=None):
        self.log_no_mode()

    def mode_select(self, mode_number):
        self.log_mode_select(mode_number)

class NEOPixelDisplay(Display):
    def __init__(self, hw, cfg, logging):
        super().__init__(cfg.modes, logging, True)

        # Colors
        self.hw = hw
        self.cfg = cfg
        self.OFF = (0, 0, 0)

        # Display init
        self.pixels = neopixel.NeoPixel(hw.NEOPIXEL_PIN, hw.NEO_PIXEL_NUM_LIGHTS, brightness=cfg.NEO_DISPLAY_BRIGHTNESS)
        self.pixels.auto_write = False
        self.pixels.fill(self.OFF)

    def same_direction_start_val(self, channel):
        """
        Calculate the start value for the display
        """
        if channel <= self.cfg.INT_HALF_CHANNELS - 1:
            start_val = self.cfg.NEO_SAME_SPEED_DIRECTION_BAR * channel
        else:
            start_val = self.cfg.NEO_SAME_NUM_SPEED_PIXELS + (self.cfg.NEO_SAME_SPEED_DIRECTION_BAR * channel)
        return start_val

    def separate_speed_to_index(self, speed):
        """
        Convert the speed percentage into pixel index
        """
        return speed * self.hw.NEO_PIXEL_NUM_LIGHTS / self.hw.NUM_CHANNELS

    def same_speed_to_index(self, speed):
        """
        Convert the speed percentage into pixel index
        """
        return speed * self.cfg.NEO_SAME_NUM_SPEED_PIXELS

    def separate_start_val(self, channel):
        """
        Calculate the start value for the display
        """
        return int(channel * (self.hw.NEO_PIXEL_NUM_LIGHTS / self.hw.NUM_CHANNELS))

    def separate_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)
        self.pixels.fill(self.OFF)
        light_state = self.update_blink()
        for (channel, (speed, direction)) in enumerate (speeds_and_directions):
            # NeoFeather lights
            if error_state:
                direction_color = self.cfg.NEO_ERROR_COLOR
            else:
                if direction == 1:
                    direction_color = self.cfg.NEO_FORWARD_COLOR
                else:
                    direction_color = self.cfg.NEO_REVERSE_COLOR
            index = self.separate_speed_to_index(speed)
            START_VAL = self.separate_start_val(channel)
            if error_state:
                if light_state:
                    for i in range(START_VAL,index+START_VAL):
                        self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = direction_color
            else:
                if index == 0:
                    if light_state:
                        self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[START_VAL]] = direction_color
                else:
                    for i in range(START_VAL,index+START_VAL):
                        self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = direction_color
        self.pixels.show()

    def same_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)
        self.pixels.fill(self.OFF)
        if error_state:
            light_state = self.update_blink()
        for (channel, (speed, direction)) in enumerate (speeds_and_directions):
            direction_start_val = self.same_direction_start_val(channel)
            if error_state:
                if light_state:
                    direction_color = self.cfg.NEO_ERROR_COLOR
                    for i in range(direction_start_val, direction_start_val + self.cfg.NEO_SAME_SPEED_DIRECTION_BAR):
                        self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = direction_color
            else:
                if direction == 1:
                    direction_color = self.cfg.NEO_FORWARD_COLOR
                else:
                    direction_color = self.cfg.NEO_REVERSE_COLOR
                for i in range(direction_start_val, direction_start_val + self.cfg.NEO_SAME_SPEED_DIRECTION_BAR):
                    self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = direction_color
                if channel == self.hw.BASE_CHANNEL:
                    index = self.same_speed_to_index(speed)
                    for i in range(self.cfg.NEO_SAME_SPEED_START_VAL,index + self.cfg.NEO_SAME_SPEED_START_VAL):
                        self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = self.cfg.NEO_SPEED_COLOR
        self.pixels.show()

    def no_mode(self, speeds_and_directions, error_state=False, non_zeros=None):
        self.pixels.fill(self.OFF)
        self.log_no_mode()
        light_state = self.update_blink()
        for (i, light) in enumerate(self.cfg.NEO_NO_MODE_LIGHTS):
            if light == 1:
                self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = self.cfg.NEO_ERROR_COLOR
            elif light == 0.5:
                if light_state:
                    self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = self.cfg.NEO_ERROR_COLOR
        self.pixels.show()

    def mode_select(self, mode_number):
        self.log_mode_select(mode_number)
        light_state = self.update_blink()
        if light_state:
            self.pixels.fill(self.cfg.NEO_SPEED_COLOR)
        else:
            self.pixels.fill(self.OFF)
        for i in range(self.cfg.NEO_MODE_SELECT_BAR * mode_number, self.cfg.NEO_MODE_SELECT_BAR * (mode_number + 1)):
            self.pixels[self.hw.NEO_PIXEL_LIGHTS_ORDER[i]] = self.cfg.NEO_FORWARD_COLOR
        self.pixels.show()

class OLEDDisplay(Display):
    def __init__(self, hw, cfg, logging):
        super().__init__(cfg.modes, logging)
        self.hw = hw
        self.cfg = cfg

        # Variable Creation
        self.speeds = [None] * hw.NUM_CHANNELS
        self.directions = [None] * hw.NUM_CHANNELS
        self.direction_bitmaps = [None] * 2
        self.mode_bitmaps = [None] * len(self.modes)
        
        # Math for how many items you need
        self.NUM_BASE_ITEMS = 3   # Big colored box and 2 black boxes 
        NUM_SPEED_ITEMS = 3 * hw.NUM_CHANNELS   # Direction, Speed percent, and Speed bar per Channel. If you change this, you're gonna need to change some variables in a couple other places too.
        NUM_MODE_ITEMS = len(cfg.modes) + 1   # Modes and a bar for selection
        if NUM_MODE_ITEMS > NUM_SPEED_ITEMS:
            NUM_DISPLAY_ITEMS = self.NUM_BASE_ITEMS + NUM_MODE_ITEMS
        else:
            NUM_DISPLAY_ITEMS = self.NUM_BASE_ITEMS + NUM_SPEED_ITEMS

        # Clear Display
        displayio.release_displays()

        # I2C Bus and Display Creation
        # This part takes a while
        i2c = busio.I2C(hw.OLED_SCL_PIN, hw.OLED_SDA_PIN)
        self.display_bus = I2CDisplayBus(i2c, device_address=0x3C)
        self.display = adafruit_displayio_ssd1306.SSD1306(self.display_bus, width=hw.OLED_DISPLAY_WIDTH, height=hw.OLED_DISPLAY_HEIGHT)
        self.splash = displayio.Group()
        self.display.root_group = self.splash
        
        # Colors
        self.coloring = displayio.Palette(2)
        self.coloring[0] = 0x000000   # Blank / Black
        self.coloring[1] = 0xFFFFFF   # Colored

        # Font
        self.font = terminalio.FONT
        
        # A dot in the corner matching the border for when you don't want a spot in an array to show
        blank_bitmap = displayio.Bitmap(1, 1, 1)
        bitmaptools.replace_color(blank_bitmap,0,1)
        
        self.blank_sprites = []
        for i in range(NUM_DISPLAY_ITEMS):
            self.blank_sprites.append(displayio.TileGrid(blank_bitmap, pixel_shader=self.coloring, x=i, y=0))
            self.splash.append(self.blank_sprites[i])

        # Bonus init for stuff that doesn't change
        self.direction_bitmaps = {"forward": self.make_string_bitmap("Forward"),
                                  "reverse": self.make_string_bitmap("Reverse")}
        
        self.error_sprite = displayio.TileGrid(self.make_string_bitmap("Zero Speeds, Please"), pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y= self.cfg.OLED_VERTICALS[0] + self.cfg.OLED_TEXT_CENTERING_VALUE)

        for i in range(len(self.mode_bitmaps)):
            if i == 0:
                v = 0
            else:
                v = round((i + 1) / 2) - 1
            if i % 2 == 0:
                h = 0
            else:
                h = 1
            mode_text = f"{self.modes[i]}"
            mode_bitmap = self.make_string_bitmap(mode_text)
            self.mode_bitmaps[i] = [mode_bitmap,h,v]
        
    def make_string_bitmap(self, string):
        string_bitmap = displayio.Bitmap(len(string) * (self.cfg.FONT_WIDTH + self.cfg.OLED_TEXT_SPACING) - self.cfg.OLED_TEXT_SPACING, self.cfg.FONT_HEIGHT,1)   
        
        for i in range(len(string)):
            if string[i] != None:
                glyph = self.font.get_glyph(ord(string[i]))
                bitmaptools.blit(string_bitmap,glyph.bitmap,x=i * (self.cfg.FONT_WIDTH + self.cfg.OLED_TEXT_SPACING),y=0,x1=glyph.tile_index * (self.cfg.FONT_WIDTH + self.cfg.FONT_SPACING),y1=0,x2=(glyph.tile_index * (self.cfg.FONT_WIDTH + self.cfg.FONT_SPACING)) + self.cfg.FONT_WIDTH,y2=self.cfg.FONT_HEIGHT,skip_source_index=0)
            else:
                pass
        
        return string_bitmap
    
    def set_borders(self):
        # Make borders, should only need to be done once
        outer_bitmap = displayio.Bitmap(self.hw.OLED_DISPLAY_WIDTH, self.hw.OLED_DISPLAY_HEIGHT, 1)
        bitmaptools.replace_color(outer_bitmap,0,1)
        outer_sprite = displayio.TileGrid(outer_bitmap, pixel_shader=self.coloring, x=0, y=0)
        self.splash[0] = outer_sprite

        top_inner_bitmap = displayio.Bitmap(self.hw.OLED_DISPLAY_WIDTH - (self.cfg.OLED_BORDER_WIDTH * 2), self.cfg.OLED_TOP_HEIGHT - (self.cfg.OLED_BORDER_WIDTH * 2), 1)
        top_inner_sprite = displayio.TileGrid(top_inner_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_BORDER_WIDTH, y=self.cfg.OLED_BORDER_WIDTH)
        self.splash[1] = top_inner_sprite

        bottom_inner_bitmap = displayio.Bitmap(self.hw.OLED_DISPLAY_WIDTH - (self.cfg.OLED_BORDER_WIDTH * 2), self.cfg.OLED_BOTTOM_HEIGHT - (self.cfg.OLED_BORDER_WIDTH * 2), 1)
        bottom_inner_sprite = displayio.TileGrid(bottom_inner_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_BORDER_WIDTH, y=(self.cfg.OLED_BORDER_WIDTH + self.cfg.OLED_TOP_HEIGHT))
        self.splash[2] = bottom_inner_sprite

    def show_direction(self):
        for (side, direction) in enumerate(self.directions):
            if self.directions[side] == 1:
                direction_sprite = displayio.TileGrid(self.direction_bitmaps["forward"], pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[side], y=self.cfg.OLED_VERTICALS[0] + self.cfg.OLED_TEXT_CENTERING_VALUE)
            else:
                direction_sprite = displayio.TileGrid(self.direction_bitmaps["reverse"], pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[side], y=self.cfg.OLED_VERTICALS[0] + self.cfg.OLED_TEXT_CENTERING_VALUE)
            self.splash[self.NUM_BASE_ITEMS + side] = direction_sprite

    def show_error(self):
        if self.splash[self.NUM_BASE_ITEMS + 1] != self.blank_sprites[self.NUM_BASE_ITEMS + 1]:
            for i in range(len(self.splash) - self.NUM_BASE_ITEMS):
                del self.splash[self.NUM_BASE_ITEMS + i]
                self.splash.insert(self.NUM_BASE_ITEMS + i, self.blank_sprites[self.NUM_BASE_ITEMS + i])
                print("Switched splash item", self.NUM_BASE_ITEMS + i)

        del self.splash[self.NUM_BASE_ITEMS]
        self.splash.insert(self.NUM_BASE_ITEMS,self.error_sprite)

    def separate_show_speed(self):
        if len(self.splash) > self.NUM_BASE_ITEMS + (3 * self.hw.NUM_CHANNELS):
            if self.splash[self.NUM_BASE_ITEMS + (3 * self.hw.NUM_CHANNELS) + 1] != self.blank_sprites[self.NUM_BASE_ITEMS + (3 * self.hw.NUM_CHANNELS) + 1]:
                for i in range(len(self.splash) - (self.NUM_BASE_ITEMS + (3 * self.hw.NUM_CHANNELS))):
                    del self.splash[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1]
                    self.splash.insert(self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1, self.blank_sprites[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1])
                    print("Switched splash item", self.NUM_BASE_ITEMS + (3 * self.hw.NUM_CHANNELS) + i)
        
        for (side, speed) in enumerate(self.speeds):
            speed_text = f"{speed} %"
            speed_bitmap = self.make_string_bitmap(speed_text)
            speed_sprite = displayio.TileGrid(speed_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[side], y= self.cfg.OLED_VERTICALS[1] + self.cfg.OLED_TEXT_CENTERING_VALUE)
            self.splash[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + side] = speed_sprite

            bar_bitmap = displayio.Bitmap(round(self.cfg.OLED_SEPARATE_BAR_WIDTH * speed/100), self.cfg.OLED_SPEED_BAR_HEIGHT, 1)
            bitmaptools.replace_color(bar_bitmap,0,1)
            bar_sprite = displayio.TileGrid(bar_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[side], y=self.cfg.OLED_VERTICALS[2])
            self.splash[self.NUM_BASE_ITEMS + (2 * self.hw.NUM_CHANNELS) + side] = bar_sprite
    
    def same_show_speed(self):
        if self.splash[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + 1] != self.blank_sprites[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + 1]:
            for i in range(len(self.splash) - (self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + 1)):
                del self.splash[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1]
                self.splash.insert(self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1, self.blank_sprites[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1])
                print("Switched splash item", self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS + i + 1)
        
        speed_text = f"{self.speeds[self.hw.BASE_CHANNEL]} %"
        speed_bitmap = self.make_string_bitmap(speed_text)
        speed_sprite = displayio.TileGrid(speed_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y= self.cfg.OLED_VERTICALS[1] + self.cfg.OLED_TEXT_CENTERING_VALUE)
        self.splash[self.NUM_BASE_ITEMS + self.hw.NUM_CHANNELS] = speed_sprite
        
        bar_bitmap = displayio.Bitmap(round(self.cfg.OLED_SAME_BAR_WIDTH * self.speeds[self.hw.BASE_CHANNEL]/100), self.cfg.OLED_SPEED_BAR_HEIGHT, 1)
        bitmaptools.replace_color(bar_bitmap,0,1)
        bar_sprite = displayio.TileGrid(bar_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y=self.cfg.OLED_VERTICALS[2])
        self.splash[self.NUM_BASE_ITEMS + (2 * self.hw.NUM_CHANNELS)] = bar_sprite 

    def separate_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)
        for (side, (speed, direction)) in enumerate(speeds_and_directions):
            self.speeds[side] = speed
            self.directions[side] = direction
        self.separate_show_speed()
        if error_state:
            self.show_error()
        else:
            self.show_direction()

    def same_speed(self, speeds_and_directions, error_state=False, non_zeros=None):
        if error_state:
            self.log_error(non_zeros)
        self.log_speed(speeds_and_directions)
        for (side, (speed, direction)) in enumerate(speeds_and_directions):
            self.speeds[side] = speed
            self.directions[side] = direction
        self.same_show_speed()
        if error_state:
            self.show_error()
        else:
            self.show_direction()

    def no_mode(self, speeds_and_directions, error_state=False):
        if self.splash[self.NUM_BASE_ITEMS + 3] != self.blank_sprites[self.NUM_BASE_ITEMS + 3]:
            for i in range(len(self.splash) - self.NUM_BASE_ITEMS - 3):
                del self.splash[self.NUM_BASE_ITEMS + i + 3]
                self.splash.insert(self.NUM_BASE_ITEMS + i + 3, self.blank_sprites[self.NUM_BASE_ITEMS + i + 3])
                print("Switched splash item", self.NUM_BASE_ITEMS + i + 3)
        
        line_0_bitmap = self.make_string_bitmap("No mode selected.")
        line_1_bitmap = self.make_string_bitmap("To run motors,")
        line_2_bitmap = self.make_string_bitmap("select a mode.")

        line_0_sprite = displayio.TileGrid(line_0_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y= self.cfg.OLED_VERTICALS[0] + self.cfg.OLED_TEXT_CENTERING_VALUE)
        line_1_sprite = displayio.TileGrid(line_1_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y= self.cfg.OLED_VERTICALS[1] + self.cfg.OLED_TEXT_CENTERING_VALUE)
        line_2_sprite = displayio.TileGrid(line_2_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[0], y= self.cfg.OLED_VERTICALS[2] + self.cfg.OLED_TEXT_CENTERING_VALUE)
        
        self.splash[self.NUM_BASE_ITEMS] = line_0_sprite
        self.splash[self.NUM_BASE_ITEMS + 1] = line_1_sprite
        self.splash[self.NUM_BASE_ITEMS + 2] = line_2_sprite

    def mode_select(self, mode_number):
        if self.splash[self.NUM_BASE_ITEMS + len(self.modes)] != self.blank_sprites[self.NUM_BASE_ITEMS + len(self.modes)]:
            for i in range(len(self.splash) - self.NUM_BASE_ITEMS - len(self.modes)):
                self.splash[self.NUM_BASE_ITEMS + len(self.modes) + i] = self.blank_sprites[self.NUM_BASE_ITEMS + len(self.modes) + i]
                print("Switched splash item", self.NUM_BASE_ITEMS + len(self.modes) + i)
                
        for i in range(len(self.modes)):    
            mode_sprite = displayio.TileGrid(self.mode_bitmaps[i][0], pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[self.mode_bitmaps[i][1]], y= self.cfg.OLED_VERTICALS[self.mode_bitmaps[i][2]] + self.cfg.OLED_TEXT_CENTERING_VALUE)
            self.splash[self.NUM_BASE_ITEMS + i] = mode_sprite
        
            if i == mode_number:
                underline_bitmap = displayio.Bitmap(((self.cfg.FONT_WIDTH + self.cfg.OLED_TEXT_SPACING) * len(f"{self.modes[i]}")) - 1, self.cfg.OLED_SELECT_UNDERLINE_HEIGHT, 1)
                bitmaptools.replace_color(underline_bitmap,0,1)
                underline_sprite = displayio.TileGrid(underline_bitmap, pixel_shader=self.coloring, x=self.cfg.OLED_HORIZONTALS[self.mode_bitmaps[i][1]], y= self.cfg.OLED_VERTICALS[self.mode_bitmaps[i][2]] + self.cfg.FONT_HEIGHT + self.cfg.OLED_UNDERLINE_CENTERING_VALUE)
                self.splash[-1] = underline_sprite

class DisplayConstructor:
    def __init__(self, hw, cfg, oled_display, neo_pixel_display, indicator_light):
        # Make things stick around
        self.indicator = indicator_light
        self.NUM_DISPLAYS = len(hw.DISPLAY_TYPES)
        self.display = [None] * self.NUM_DISPLAYS
        self.modes = cfg.modes

        # Construction
        i=0
        logging_state = True
        if "NEO_PIXEL" in hw.DISPLAY_TYPES:
            self.display[i] = neo_pixel_display(hw, cfg, logging=logging_state)
            i += 1
            logging_state = False
        if "OLED" in hw.DISPLAY_TYPES:
            self.display[i] = oled_display(hw, cfg, logging=logging_state)
            self.display[i].set_borders()
            i += 1
            logging_state = False

    def display_error(self, mode_number, speeds_and_directions, non_zeros):
        self.indicator.show_on()
        for i in range(self.NUM_DISPLAYS):
            if self.modes[mode_number] == "separate":
                self.display[i].separate_speed(speeds_and_directions, True, non_zeros)
            elif self.modes[mode_number] == "same_speed":
                self.display[i].same_speed(speeds_and_directions, True, non_zeros)
            elif self.modes[mode_number] == "no_mode":
                self.display[i].no_mode(speeds_and_directions, True, non_zeros)
    
    def display_speed(self, mode_number, speeds_and_directions):
        self.indicator.show_on()
        for i in range(self.NUM_DISPLAYS):
            if self.modes[mode_number] == "separate":
                self.display[i].separate_speed(speeds_and_directions)
            elif self.modes[mode_number] == "same_speed":
                self.display[i].same_speed(speeds_and_directions)
            elif self.modes[mode_number] == "no_mode":
                self.display[i].no_mode(speeds_and_directions)
                
    def display_mode_select(self, mode_number):
        self.indicator.show_on()
        for i in range(self.NUM_DISPLAYS):
            self.display[i].mode_select(mode_number)

# This is here so I don't have to import all this into the main code just to do this there
display = DisplayConstructor(hw, cfg, OLEDDisplay, NEOPixelDisplay, indicator)
