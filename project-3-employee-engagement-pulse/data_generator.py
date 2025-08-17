import random
import json
from datetime import datetime, timedelta
import time
from typing import List, Dict

class DemoDataGenerator:
    def __init__(self):
        self.team_members = {
            'U001': {'name': 'Sarah Chen', 'role': 'Team Lead', 'sentiment_base': 7.5},
            'U002': {'name': 'Mike Rodriguez', 'role': 'Senior Dev', 'sentiment_base': 6.5},
            'U003': {'name': 'Emma Watson', 'role': 'UX Designer', 'sentiment_base': 7.0},
            'U004': {'name': 'Alex Kumar', 'role': 'Junior Dev', 'sentiment_base': 5.5},
            'U005': {'name': 'Lisa Park', 'role': 'Product Manager', 'sentiment_base': 6.8},
            'U006': {'name': 'Tom Wilson', 'role': 'DevOps', 'sentiment_base': 6.0},
            'U007': {'name': 'Rachel Green', 'role': 'QA Engineer', 'sentiment_base': 6.2},
            'U008': {'name': 'David Lee', 'role': 'Backend Dev', 'sentiment_base': 6.7},
        }
        
        self.message_templates = {
            'standup': {
                'positive': [
                    "Good morning team! 🌟 Yesterday I completed {task}. Today focusing on {next_task}. Feeling great about our progress!",
                    "Morning all! ☕ Wrapped up {task} yesterday. Moving on to {next_task} today. No blockers!",
                    "Hey team! Yesterday: ✅ {task}. Today: working on {next_task}. Everything on track 👍",
                ],
                'neutral': [
                    "Morning. Yesterday: {task}. Today: {next_task}. No blockers.",
                    "Standup: Finished {task}, starting {next_task} today.",
                    "Yesterday - {task}, Today - {next_task}, no issues",
                ],
                'stressed': [
                    "Morning... still debugging {task}. Might need help with {next_task} later 😅",
                    "Yesterday: struggled with {task}. Today: trying to finish {next_task}. Running behind schedule",
                    "Standup: {task} taking longer than expected. Will try to start {next_task} if time permits",
                ]
            },
            'collaboration': {
                'positive': [
                    "Great work on {feature} @{teammate}! The implementation looks solid 💪",
                    "Thanks for the help with {issue} @{teammate}! Really appreciate it 🙏",
                    "@{teammate} your solution for {feature} is brilliant! 🎉",
                ],
                'neutral': [
                    "@{teammate} can you review {feature} when you get a chance?",
                    "FYI @{teammate}, I've updated {feature} based on feedback",
                    "@{teammate} the {feature} is ready for testing",
                ],
                'stressed': [
                    "@{teammate} need urgent help with {issue}. Been stuck for hours 😞",
                    "Anyone available? {issue} is blocking the release @{teammate}",
                    "@{teammate} this {issue} is more complex than we thought... 😰",
                ]
            },
            'general': {
                'positive': [
                    "Just deployed {feature} to production! 🚀 Everything looking good!",
                    "Team lunch was awesome! Thanks for organizing @{teammate} 🍕",
                    "Client loved the demo! Great job everyone! 🎊",
                    "Finally solved that {issue}! Feels good 😄",
                ],
                'neutral': [
                    "FYI: {feature} deployment scheduled for tomorrow",
                    "Meeting notes from today's sync are in the wiki",
                    "Reminder: code freeze starts Friday",
                    "Updated the {feature} documentation",
                ],
                'stressed': [
                    "Another late night fixing {issue}... 😴",
                    "Weekend work again to meet the deadline 😔",
                    "This {issue} is driving me crazy. Third attempt today",
                    "Why is {feature} failing in prod but not in staging?? 🤯",
                    "I think we seriously underestimated {feature}",
                ]
            },
            'burnout_indicators': {
                'mild': [
                    "Feeling a bit overwhelmed with all these tasks",
                    "Could use a break after this sprint",
                    "Been putting in long hours lately",
                ],
                'moderate': [
                    "I'm exhausted. This pace isn't sustainable 😓",
                    "Can't remember the last time I left on time",
                    "Starting to make silly mistakes. Need to slow down",
                ],
                'severe': [
                    "I'm completely burnt out. Need to take some time off",
                    "Can't do this anymore. Too much pressure",
                    "My work-life balance is completely shot 😭",
                ]
            }
        }
        
        self.tasks = [
            "authentication module", "API integration", "database optimization",
            "user dashboard", "payment processing", "search functionality",
            "notification system", "data migration", "performance testing",
            "security audit", "mobile responsiveness", "caching layer",
            "error handling", "logging system", "CI/CD pipeline"
        ]
        
        self.issues = [
            "memory leak", "race condition", "authentication bug",
            "database deadlock", "API timeout", "UI rendering issue",
            "data inconsistency", "performance bottleneck", "security vulnerability",
            "deployment failure", "test failures", "merge conflicts"
        ]
        
        self.features = [
            "user profile", "analytics dashboard", "export functionality",
            "real-time updates", "bulk operations", "advanced filters",
            "reporting module", "integration API", "mobile app",
            "admin panel", "search feature", "notification center"
        ]
        
        self.reactions = {
            'positive': ['thumbsup', 'clap', 'heart', 'fire', 'rocket', 'star'],
            'neutral': ['eyes', 'white_check_mark', 'ok_hand'],
            'negative': ['confused', 'worried', 'disappointed']
        }

    def generate_scenario_messages(self, channel_id: str = 'C001', days_back: int = 30) -> List[Dict]:
        messages = []
        current_time = datetime.now()
        start_time = current_time - timedelta(days=days_back)
        
        # Generate messages for each day
        for day in range(days_back):
            date = start_time + timedelta(days=day)
            
            # Determine phase of project (affects stress levels)
            week_num = day // 7
            phase = self._get_project_phase(week_num)
            
            # Morning standup (weekdays only)
            if date.weekday() < 5:  # Monday = 0, Sunday = 6
                messages.extend(self._generate_standup_messages(date, channel_id, phase))
            
            # Regular work hours messages
            messages.extend(self._generate_workday_messages(date, channel_id, phase))
            
            # Occasional after-hours messages (higher during crunch)
            if phase['stress_level'] > 0.6 and random.random() < 0.3:
                messages.extend(self._generate_afterhours_messages(date, channel_id, phase))
        
        return messages

    def _get_project_phase(self, week_num: int) -> Dict:
        phases = [
            {'name': 'planning', 'stress_level': 0.3, 'sentiment_modifier': 0.2},
            {'name': 'early_development', 'stress_level': 0.4, 'sentiment_modifier': 0.1},
            {'name': 'sprint_middle', 'stress_level': 0.5, 'sentiment_modifier': 0},
            {'name': 'sprint_end', 'stress_level': 0.8, 'sentiment_modifier': -0.3},
            {'name': 'release_prep', 'stress_level': 0.9, 'sentiment_modifier': -0.4},
            {'name': 'post_release', 'stress_level': 0.2, 'sentiment_modifier': 0.3},
        ]
        return phases[min(week_num, len(phases) - 1)]

    def _generate_standup_messages(self, date: datetime, channel_id: str, phase: Dict) -> List[Dict]:
        messages = []
        standup_time = date.replace(hour=9, minute=30)
        
        # Each team member posts standup
        for user_id, user_info in random.sample(list(self.team_members.items()), 
                                                min(6, len(self.team_members))):
            sentiment = self._calculate_sentiment(user_info['sentiment_base'], phase)
            
            if sentiment > 6.5:
                template_key = 'positive'
            elif sentiment > 4.5:
                template_key = 'neutral'
            else:
                template_key = 'stressed'
            
            message_text = random.choice(self.message_templates['standup'][template_key])
            message_text = message_text.format(
                task=random.choice(self.tasks),
                next_task=random.choice(self.tasks)
            )
            
            message = self._create_message(
                user_id, user_info['name'], message_text,
                standup_time + timedelta(minutes=random.randint(0, 30)),
                channel_id
            )
            
            # Add reactions
            if random.random() < 0.3:
                message['reactions'] = self._generate_reactions(sentiment)
            
            messages.append(message)
        
        return messages

    def _generate_workday_messages(self, date: datetime, channel_id: str, phase: Dict) -> List[Dict]:
        messages = []
        num_messages = random.randint(5, 15)
        
        for _ in range(num_messages):
            # Random user and time
            user_id, user_info = random.choice(list(self.team_members.items()))
            hour = random.randint(10, 18)
            minute = random.randint(0, 59)
            msg_time = date.replace(hour=hour, minute=minute)
            
            # Calculate sentiment
            sentiment = self._calculate_sentiment(user_info['sentiment_base'], phase)
            
            # Choose message type
            msg_type = random.choice(['collaboration', 'general'])
            
            if sentiment > 6.5:
                template_key = 'positive'
            elif sentiment > 4.5:
                template_key = 'neutral'
            else:
                template_key = 'stressed'
            
            message_text = random.choice(self.message_templates[msg_type][template_key])
            
            # Format message
            teammate_id, teammate_info = random.choice(
                [(k, v) for k, v in self.team_members.items() if k != user_id]
            )
            
            message_text = message_text.format(
                feature=random.choice(self.features),
                issue=random.choice(self.issues),
                task=random.choice(self.tasks),
                teammate=teammate_info['name']
            )
            
            message = self._create_message(
                user_id, user_info['name'], message_text, msg_time, channel_id
            )
            
            # Add reactions (more likely for positive messages)
            reaction_chance = 0.5 if sentiment > 6 else 0.2
            if random.random() < reaction_chance:
                message['reactions'] = self._generate_reactions(sentiment)
            
            # Occasionally add burnout indicators
            if phase['stress_level'] > 0.7 and random.random() < 0.1:
                if sentiment < 5:
                    severity = 'moderate' if phase['stress_level'] > 0.8 else 'mild'
                    burnout_msg = random.choice(self.message_templates['burnout_indicators'][severity])
                    
                    burnout_message = self._create_message(
                        user_id, user_info['name'], burnout_msg,
                        msg_time + timedelta(minutes=random.randint(1, 5)),
                        channel_id
                    )
                    messages.append(burnout_message)
            
            messages.append(message)
        
        return messages

    def _generate_afterhours_messages(self, date: datetime, channel_id: str, phase: Dict) -> List[Dict]:
        messages = []
        
        # Evening message
        if random.random() < 0.5:
            user_id, user_info = random.choice(list(self.team_members.items()))
            hour = random.randint(19, 23)
            msg_time = date.replace(hour=hour, minute=random.randint(0, 59))
            
            stressed_messages = [
                f"Still working on {random.choice(self.issues)}... gonna be a long night 😩",
                f"Anyone else still online? This {random.choice(self.features)} is killing me",
                "I'll finish this tomorrow. Too tired to think straight 😴",
                f"Finally heading home. {random.choice(self.tasks)} will have to wait",
            ]
            
            message = self._create_message(
                user_id, user_info['name'],
                random.choice(stressed_messages),
                msg_time, channel_id
            )
            messages.append(message)
        
        # Weekend message (if it's Friday/Saturday)
        if date.weekday() in [4, 5] and random.random() < 0.3:
            user_id, user_info = random.choice(list(self.team_members.items()))
            hour = random.randint(10, 16)
            msg_time = (date + timedelta(days=1)).replace(hour=hour, minute=random.randint(0, 59))
            
            weekend_messages = [
                f"Weekend deploy of {random.choice(self.features)} completed ✅",
                f"Coming in to fix {random.choice(self.issues)}. Should only take a few hours...",
                "Why do production issues always happen on weekends? 😤",
                f"Quick weekend check on {random.choice(self.tasks)}. All good!",
            ]
            
            message = self._create_message(
                user_id, user_info['name'],
                random.choice(weekend_messages),
                msg_time, channel_id
            )
            messages.append(message)
        
        return messages

    def _calculate_sentiment(self, base: float, phase: Dict) -> float:
        # Add phase modifier and random variation
        sentiment = base + phase['sentiment_modifier'] + random.uniform(-1.5, 1.5)
        return max(1, min(10, sentiment))

    def _generate_reactions(self, sentiment: float) -> List[Dict]:
        reactions = []
        
        if sentiment > 6:
            reaction_pool = self.reactions['positive']
        elif sentiment > 4:
            reaction_pool = self.reactions['neutral']
        else:
            reaction_pool = self.reactions['negative']
        
        num_reactions = random.randint(1, 3)
        for reaction_name in random.sample(reaction_pool, min(num_reactions, len(reaction_pool))):
            reactions.append({
                'name': reaction_name,
                'count': random.randint(1, 4),
                'users': random.sample(list(self.team_members.keys()), 
                                     random.randint(1, min(3, len(self.team_members))))
            })
        
        return reactions

    def _create_message(self, user_id: str, user_name: str, text: str, 
                       timestamp: datetime, channel_id: str) -> Dict:
        return {
            'ts': str(timestamp.timestamp()),
            'user': user_id,
            'user_info': {'name': user_name},
            'text': text,
            'channel': channel_id,
            'type': 'message',
            'subtype': None,
            'thread_ts': None,
            'reactions': []
        }

    def save_to_file(self, messages: List[Dict], filename: str = 'demo_messages.json'):
        with open(filename, 'w') as f:
            json.dump(messages, f, indent=2)
        print(f"Generated {len(messages)} messages and saved to {filename}")

    def generate_demo_data(self):
        # Generate messages for test-buildathon channel
        messages = self.generate_scenario_messages('C_TEST_BUILDATHON', days_back=30)
        
        # Sort by timestamp
        messages.sort(key=lambda x: float(x['ts']))
        
        return messages


if __name__ == "__main__":
    generator = DemoDataGenerator()
    messages = generator.generate_demo_data()
    generator.save_to_file(messages)
    
    # Print statistics
    print(f"\nGenerated {len(messages)} messages")
    print(f"Date range: {datetime.fromtimestamp(float(messages[0]['ts']))} to {datetime.fromtimestamp(float(messages[-1]['ts']))}")
    print(f"Unique users: {len(set(m['user'] for m in messages))}")
    print(f"Messages with reactions: {sum(1 for m in messages if m.get('reactions'))}")